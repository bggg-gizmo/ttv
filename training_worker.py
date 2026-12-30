"""Isolated real Transformers/PEFT training and adapter inference; local files only."""
import argparse,hashlib,json,os,time,traceback
from pathlib import Path

def save(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True);temp=path.with_suffix(path.suffix+'.partial')
    with temp.open('w',encoding='utf-8') as stream:json.dump(value,stream,indent=2);stream.flush();os.fsync(stream.fileno())
    temp.replace(path)

def emit(value):print(json.dumps(value,ensure_ascii=True),flush=True)

def wait_dependencies(pids):
    if not pids or os.name!='nt':return
    import ctypes
    from ctypes import wintypes as W
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD];kernel.OpenProcess.restype=W.HANDLE
    kernel.WaitForSingleObject.argtypes=[W.HANDLE,W.DWORD];kernel.CloseHandle.argtypes=[W.HANDLE]
    for pid in pids:
        handle=kernel.OpenProcess(0x00100000,False,int(pid))
        if handle:
            emit({'event':'waiting','message':'Waiting for an owned prerequisite operation'})
            try:kernel.WaitForSingleObject(handle,0xffffffff)
            finally:kernel.CloseHandle(handle)

def load_base(request):
    base=Path(request['base']);marker=base/'base-model.json'
    if not marker.is_file():raise ValueError('Install and verify a complete trainable base first; GGUF is not a training base')
    card=json.loads(marker.read_text(encoding='utf-8'))
    if not card.get('verified_assets'):raise ValueError('Unverified training base')
    import torch
    from transformers import AutoTokenizer,AutoModelForCausalLM
    device=request.get('device','cpu')
    if device not in ('cpu','cuda') or device=='cuda' and not torch.cuda.is_available():raise ValueError('Selected training device is unavailable')
    torch.set_num_threads(int(request.get('threads',4)))
    tokenizer=AutoTokenizer.from_pretrained(base,local_files_only=True,trust_remote_code=False)
    if tokenizer.pad_token_id is None:tokenizer.pad_token=tokenizer.eos_token
    model=AutoModelForCausalLM.from_pretrained(base,local_files_only=True,trust_remote_code=False,torch_dtype=torch.float32,low_cpu_mem_usage=True)
    model.to(device);return model,tokenizer,card,device

def train(request):
    wait_dependencies(request.get('after_pids',[]))
    import torch
    from peft import LoraConfig,get_peft_model,PeftModel
    started=time.monotonic();output=Path(request['output']);output.mkdir(parents=True,exist_ok=True)
    dataset=Path(request['dataset']);data_hash=hashlib.sha256(dataset.read_bytes()).hexdigest()
    if data_hash!=request['dataset_sha256']:raise ValueError('Training dataset integrity check failed')
    steps=int(request.get('steps',10));sequence=int(request.get('sequence',128));rank=int(request.get('rank',4));lr=float(request.get('learning_rate',.0002))
    if not 1<=steps<=100000 or not 32<=sequence<=2048 or not 1<=rank<=64 or not 0<lr<=.01:raise ValueError('Invalid training configuration')
    torch.manual_seed(int(request.get('seed',42)));emit({'event':'loading','message':'Loading verified trainable base on '+request.get('device','cpu')})
    model,tokenizer,base,device=load_base(request)
    if device=='cpu' and sum(p.numel() for p in model.parameters())>1_000_000_000:raise ValueError('This CPU preset is limited to bases below one billion parameters')
    targets=request.get('target_modules',['q_proj','v_proj'])
    if not targets or not all(any(name.endswith('.'+target) for name,_ in model.named_modules()) for target in targets):raise ValueError('LoRA targets do not match the selected architecture')
    resume=Path(request['resume']) if request.get('resume') else None;completed=0
    if resume:
        previous=json.loads((resume/'training-state.json').read_text(encoding='utf-8'))
        if previous['dataset_sha256']!=data_hash or previous['base_revision']!=base['revision'] or previous['rank']!=rank:raise ValueError('Checkpoint/base/dataset/rank mismatch')
        model=PeftModel.from_pretrained(model,resume,is_trainable=True);completed=previous['step']
    else:model=get_peft_model(model,LoraConfig(r=rank,lora_alpha=rank*2,lora_dropout=0.,target_modules=targets,bias='none',task_type='CAUSAL_LM'))
    model.peft_config['default'].base_model_name_or_path=base['repo']
    model.config.use_cache=False
    params=[p for p in model.parameters() if p.requires_grad]
    initial=[p.detach().clone() for p in params];optimizer=torch.optim.AdamW(params,lr=lr)
    if resume:
        optimizer.load_state_dict(torch.load(resume/'optimizer.pt',map_location=device,weights_only=True))
        torch.set_rng_state(torch.load(resume/'rng.pt',map_location='cpu',weights_only=True))
    examples=[];truncated=0
    for line in dataset.read_text(encoding='utf-8').splitlines():
        if not line.strip():continue
        row=json.loads(line);text=row.get('text')
        if text is None:text=tokenizer.apply_chat_template(row['messages'],tokenize=False,add_generation_prompt=False)
        encoded=tokenizer(text,return_tensors='pt',add_special_tokens=True)
        if encoded['input_ids'].shape[1]<2:raise ValueError('A training example needs at least two tokens')
        if encoded['input_ids'].shape[1]>sequence:truncated+=1
        examples.append({key:value[:,:sequence].to(device) for key,value in encoded.items()})
    if not examples:raise ValueError('No usable training examples')
    evaluation=examples[-1];training=examples[:-1] if len(examples)>1 else examples
    evaluation_kind='held-out final example' if len(examples)>1 else 'training example only; no held-out set'
    def loss(batch):return model(**batch,labels=batch['input_ids']).loss
    model.eval()
    with torch.no_grad():before=float(loss(evaluation))
    history=[];last_checkpoint=None;cancel=Path(request['cancel_file'])
    def checkpoint(step):
        nonlocal last_checkpoint
        folder=output/'checkpoints'/('step-'+str(step));folder.mkdir(parents=True,exist_ok=True)
        model.save_pretrained(folder,safe_serialization=True);torch.save(optimizer.state_dict(),folder/'optimizer.pt');torch.save(torch.get_rng_state(),folder/'rng.pt')
        save(folder/'training-state.json',dict(step=step,dataset_sha256=data_hash,base_revision=base['revision'],rank=rank,losses=history))
        last_checkpoint=folder;return folder
    model.train()
    for step in range(completed,steps):
        if cancel.exists():break
        optimizer.zero_grad(set_to_none=True);value=loss(training[step%len(training)])
        if not torch.isfinite(value):raise RuntimeError('Non-finite training loss')
        value.backward();torch.nn.utils.clip_grad_norm_(params,1.);optimizer.step();completed=step+1
        history.append(float(value.detach()));checkpoint(completed)
        emit(dict(event='step',step=completed,steps=steps,loss=history[-1],checkpoint=str(last_checkpoint)))
    model.eval()
    with torch.no_grad():after=float(loss(evaluation))
    delta=sum(float((p.detach()-old).float().abs().sum()) for p,old in zip(params,initial))
    status='paused' if cancel.exists() else 'completed'
    if completed and last_checkpoint is None:checkpoint(completed)
    if status=='completed' and delta<=0:raise RuntimeError('No trainable parameter change was observed')
    adapter=output/'adapter';model.save_pretrained(adapter,safe_serialization=True)
    result=dict(status=status,step=completed,steps=steps,trainable_parameters=sum(p.numel() for p in params),parameter_delta_l1=delta,
        evaluation_before=before,evaluation_after=after,evaluation_kind=evaluation_kind,truncated_examples=truncated,
        dataset_sha256=data_hash,base_id=base['id'],base_revision=base['revision'],adapter=str(adapter),
        checkpoint=str(last_checkpoint) if last_checkpoint else None,seconds=round(time.monotonic()-started,3),device=device,rank=rank)
    save(request['result'],result);emit(dict(event='finished',**result))

def generate(request):
    import torch
    from peft import PeftModel
    model,tokenizer,base,device=load_base(request);model=PeftModel.from_pretrained(model,request['adapter']);model.eval()
    messages=list(request['messages']);budget=int(request.get('context_tokens',8192))-int(request.get('max_tokens',512))-96;omitted=0
    if budget<128:raise ValueError('Increase the context window or reduce the reply limit')
    started=time.monotonic()
    while True:
        text=tokenizer.apply_chat_template(messages,tokenize=False,add_generation_prompt=True)
        encoded=tokenizer(text,return_tensors='pt').to(device)
        if encoded['input_ids'].shape[1]<=budget:break
        start=1 if messages and messages[0]['role']=='system' else 0
        if len(messages)-start<=1:raise ValueError('The latest message and instructions exceed this context window')
        count=2 if len(messages)-start>2 and messages[start]['role']=='user' and messages[start+1]['role']=='assistant' else 1
        del messages[start:start+count];omitted+=count
    from transformers import TextIteratorStreamer,StoppingCriteria,StoppingCriteriaList
    import threading,queue
    cancel=Path(request['cancel_file']);streamer=TextIteratorStreamer(tokenizer,skip_prompt=True,skip_special_tokens=True,timeout=1)
    class Stop(StoppingCriteria):
        def __call__(self,*args,**kwargs):return cancel.exists()
    failures=[];tokens=[]
    def run():
        try:
            with torch.no_grad():
                generated=model.generate(**encoded,max_new_tokens=int(request.get('max_tokens',512)),do_sample=float(request.get('temperature',.1))>0,
                    temperature=max(.01,float(request.get('temperature',.1))),streamer=streamer,stopping_criteria=StoppingCriteriaList([Stop()]),pad_token_id=tokenizer.pad_token_id)
                tokens.append(int(generated.shape[1]-encoded['input_ids'].shape[1]))
        except BaseException:failures.append(traceback.format_exc());streamer.end()
    thread=threading.Thread(target=run,daemon=True);thread.start();pieces=[]
    while True:
        try:chunk=next(streamer)
        except queue.Empty:
            if not thread.is_alive():break
            continue
        except StopIteration:break
        pieces.append(chunk);emit({'event':'token','text':chunk})
    thread.join()
    if failures:raise RuntimeError(failures[0])
    if cancel.exists():raise InterruptedError('Adapter generation cancelled')
    result=dict(text=''.join(pieces),usage=dict(prompt_tokens=int(encoded['input_ids'].shape[1]),completion_tokens=tokens[0] if tokens else 0),
        context=dict(tokens=int(encoded['input_ids'].shape[1]),limit=int(request.get('context_tokens',8192)),omitted_messages=omitted),
        performance=dict(generation_seconds=round(time.monotonic()-started,3)),adapter_loaded=True)
    if not result['text'].strip():raise RuntimeError('The trained adapter returned no text')
    save(request['result'],result);emit({'event':'finished'})

def main():
    parser=argparse.ArgumentParser();parser.add_argument('request',type=Path);args=parser.parse_args()
    request=json.loads(args.request.read_text(encoding='utf-8'))
    try:
        if request.get('operation')=='generate':generate(request)
        else:train(request)
    except BaseException:
        save(request['result'],dict(status='failed',error=traceback.format_exc()));raise

if __name__=='__main__':main()
