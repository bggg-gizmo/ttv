"""Real isolated CPU PEFT jobs and trained-adapter reuse, without touching GGUF weights."""

from ttv.core.paths import worker_path
import hashlib,json,os,queue,shutil,subprocess,sys,threading,time,uuid
from pathlib import Path
from ttv.agents.local_agents import atomic
from ttv.core.render_guard import serialized

def root(private_root):return Path(private_root)/'training'
def base_path(identifier='qwen25-05b'):
    from ttv.models.studio_models import engines
    if not identifier or any(c not in 'abcdefghijklmnopqrstuvwxyz0123456789-_' for c in identifier):raise ValueError('Invalid training base ID')
    return engines()/'training/models'/identifier
def worker():return worker_path("training")
def python():
    from ttv.models.studio_models import engines
    custom=engines()/'training/python/python.exe'
    return custom if custom.exists() else engines()/'image-studio/python/python.exe'
def identifier(value):
    if len(value)!=32 or any(c not in '0123456789abcdef' for c in value):raise ValueError('Invalid training artifact ID')
    return value
def card(private_root,value):
    return json.loads((root(private_root)/'adapters'/identifier(value)/'trained-model.json').read_text(encoding='utf-8'))
def trained_models(private_root):
    result=[]
    for file in sorted((root(private_root)/'adapters').glob('*/trained-model.json')):
        item=json.loads(file.read_text(encoding='utf-8'))
        if item.get('parameter_delta_l1',0)<=0 or not (file.parent/'adapter_model.safetensors').is_file():continue
        result.append(dict(id='trained:'+item['id'],name=item['name']+' · trained HF adapter'+(' · inference verified' if item.get('inference_verified') else ' · inference unverified'),
            kind='chat',family='hf-peft',installed=(base_path(item['base_id'])/'base-model.json').is_file(),unrestricted=False,gib=0,training_verified=True,inference_verified=bool(item.get('inference_verified'))))
    return result

def run_worker(request,progress,cancelled,on_chunk=None):
    folder=Path(request['result']).parent;folder.mkdir(parents=True,exist_ok=True)
    request_path=folder/('request-'+uuid.uuid4().hex+'.json');atomic(request_path,request)
    if not python().is_file():raise RuntimeError('Install the portable CPU Transformers runtime first')
    events=queue.Queue();process=subprocess.Popen([str(python()),str(worker()),str(request_path)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
        stdin=subprocess.DEVNULL,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),env={**os.environ,'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1','TOKENIZERS_PARALLELISM':'false'})
    def pump():
        for line in process.stdout:events.put(line.decode('utf-8',errors='replace'))
        events.put(None)
    reader=threading.Thread(target=pump,daemon=True);reader.start();last=[];cancel_since=None;resources={}
    try:
        while True:
            if cancelled():
                Path(request['cancel_file']).touch(exist_ok=True)
                if cancel_since is None:cancel_since=time.monotonic();progress(0.,'Cancellation requested; finishing the current step and checkpoint')
                if time.monotonic()-cancel_since>120:raise TimeoutError('Training did not finish its current step within the cancellation grace period')
            from ttv.core.optional_engines import _process_memory
            for key,value in _process_memory(process).items():resources[key]=max(resources.get(key,0),value)
            try:line=events.get(timeout=.2)
            except queue.Empty:
                if process.poll() is not None and not reader.is_alive():break
                continue
            if line is None:break
            with (folder/'worker.log').open('a',encoding='utf-8') as stream:stream.write(line)
            try:event=json.loads(line)
            except ValueError:last.append(line.strip());last=last[-15:];continue
            if event.get('event')=='step':progress(event['step']/max(1,event['steps']),f"Training step {event['step']}/{event['steps']} · loss {event['loss']:.5f} · checkpoint saved")
            elif event.get('event')=='token' and on_chunk:on_chunk(event.get('text',''))
            elif event.get('message'):progress(.02,event['message'])
        process.wait(timeout=30)
        report=Path(request['result'])
        if process.returncode or not report.exists():raise RuntimeError('Training runtime failed: '+'\n'.join(last[-5:]))
        result=json.loads(report.read_text(encoding='utf-8'));result['resources']=resources;atomic(report,result)
        if result.get('status')=='failed':raise RuntimeError(result.get('error','Training failed'))
        return result
    finally:
        if process.poll() is None:process.kill();process.wait(timeout=15)

@serialized
def train(private_root,dataset,name,options,progress,cancelled):
    from ttv.training.training_data import read_examples
    dataset=Path(dataset);read_examples(dataset)
    base=base_path(options.get('base_id','qwen25-05b'))
    if not (base/'base-model.json').is_file():raise ValueError('The complete verified trainable base has not finished installing')
    if shutil.disk_usage(root(private_root).parent).free<2*1024**3:raise OSError('Keep 2 GiB free for training checkpoints and outputs')
    job_id=uuid.uuid4().hex;folder=root(private_root)/'jobs'/job_id;folder.mkdir(parents=True)
    dataset_hash=hashlib.sha256(dataset.read_bytes()).hexdigest()
    request=dict(options,operation='train',base=str(base),dataset=str(dataset),dataset_sha256=dataset_hash,output=str(folder),result=str(folder/'result.json'),cancel_file=str(folder/'cancel'))
    result=run_worker(request,progress,cancelled);result['job_id']=job_id
    if result['status']=='completed' and result.get('parameter_delta_l1',0)>0:
        target=root(private_root)/'adapters'/job_id;target.mkdir(parents=True)
        for file in Path(result['adapter']).iterdir():
            if file.is_file():shutil.copy2(file,target/file.name)
        if (base/'LICENSE').is_file():shutil.copy2(base/'LICENSE',target/'BASE-MODEL-LICENSE.txt')
        info=dict(id=job_id,name=name.strip() or 'Trained adapter',base_id=result['base_id'],base_revision=result['base_revision'],
            parameter_delta_l1=result['parameter_delta_l1'],trainable_parameters=result['trainable_parameters'],dataset_sha256=dataset_hash,
            rank=result['rank'],training_verified=True,inference_verified=False,private_user_artifact=True,
            adapter_sha256=hashlib.sha256((target/'adapter_model.safetensors').read_bytes()).hexdigest())
        atomic(target/'trained-model.json',info);result['model_id']='trained:'+job_id
    atomic(folder/'result.json',result);return result

def generate(private_root,model_id,messages,progress,cancelled,on_chunk,max_tokens,context_tokens,temperature):
    value=identifier(model_id.removeprefix('trained:'));info=card(private_root,value);folder=root(private_root)/'generation'/uuid.uuid4().hex
    folder.mkdir(parents=True);request=dict(operation='generate',base=str(base_path(info['base_id'])),adapter=str(root(private_root)/'adapters'/value),
        messages=messages,max_tokens=max_tokens,context_tokens=context_tokens,temperature=temperature,device='cpu',threads=4,
        result=str(folder/'result.json'),cancel_file=str(folder/'cancel'))
    progress(.03,'Loading the exact selected trained adapter locally')
    result=run_worker(request,progress,cancelled,on_chunk)
    info['inference_verified']=True;atomic(root(private_root)/'adapters'/value/'trained-model.json',info);return result

def import_adapter(private_root,source):
    source=Path(source);info=json.loads((source/'trained-model.json').read_text(encoding='utf-8'))
    if not info.get('training_verified') or info.get('parameter_delta_l1',0)<=0:raise ValueError('Adapter has no recorded genuine weight-update evidence')
    path=source/'adapter_model.safetensors'
    if hashlib.sha256(path.read_bytes()).hexdigest()!=info.get('adapter_sha256'):raise ValueError('Adapter integrity check failed')
    config=json.loads((source/'adapter_config.json').read_text(encoding='utf-8'))
    if config.get('peft_type')!='LORA' or config.get('task_type')!='CAUSAL_LM':raise ValueError('This workflow requires a causal-language LoRA adapter')
    base_path(info['base_id']);value=uuid.uuid4().hex;target=root(private_root)/'adapters'/value;target.mkdir(parents=True)
    for name in ('adapter_model.safetensors','adapter_config.json','README.md','BASE-MODEL-LICENSE.txt'):
        if (source/name).is_file():shutil.copy2(source/name,target/name)
    info.update(id=value,inference_verified=False,private_user_artifact=True);atomic(target/'trained-model.json',info);return info

def export_adapter(private_root,value,destination):
    source=root(private_root)/'adapters'/identifier(value);info=card(private_root,value)
    target=Path(destination)/('TTV-adapter-'+value[:8]);target.mkdir(parents=True,exist_ok=False)
    for name in ('trained-model.json','adapter_model.safetensors','adapter_config.json','README.md','BASE-MODEL-LICENSE.txt'):
        if (source/name).is_file():shutil.copy2(source/name,target/name)
    return target
