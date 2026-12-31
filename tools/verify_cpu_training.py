"""Real CPU weight-update, checkpoint/resume and stored-adapter inference check."""
import argparse,json,os,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent));sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from ttv.training.training_worker import wait_dependencies
from ttv.training.training_data import DatasetStore
from ttv.training.model_training import train,generate,root

parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',type=Path,required=True);parser.add_argument('--dataset',type=Path,required=True)
parser.add_argument('--after-pid',type=int,action='append',default=[]);args=parser.parse_args()
args.root.mkdir(parents=True,exist_ok=True)
wait_dependencies(args.after_pid)
store=DatasetStore(root(args.root)/'datasets');dataset=store.import_file(args.dataset,'Project documentation training data')
options=dict(base_id='qwen25-05b',steps=3,sequence=128,rank=4,learning_rate=.0002,threads=4,seed=42,device='cpu')
def progress(f,m):print(m,flush=True)
first=train(args.root,store.path(dataset['id']),'CPU LoRA project knowledge',options,progress,lambda:False)
assert first['parameter_delta_l1']>0 and first['status']=='completed' and first['checkpoint']
resumed=train(args.root,store.path(dataset['id']),'CPU LoRA resumed',dict(options,steps=4,resume=first['checkpoint']),progress,lambda:False)
assert resumed['parameter_delta_l1']>0 and resumed['step']==4
reply=generate(args.root,resumed['model_id'],[{'role':'user','content':'What is TTV?'}],progress,lambda:False,None,32,2048,.1)
assert reply['adapter_loaded'] and reply['text'].strip()
report=dict(ok=True,method='Actual CPU PEFT weight updates on owner project documentation, checkpoint resume and cold adapter reload for text generation',
    base_id=first['base_id'],steps_initial=first['step'],steps_after_resume=resumed['step'],rank=first['rank'],
    trainable_parameters=first['trainable_parameters'],initial_delta_l1=first['parameter_delta_l1'],resumed_delta_l1=resumed['parameter_delta_l1'],
    evaluation_before=first['evaluation_before'],evaluation_after=first['evaluation_after'],evaluation_kind=first['evaluation_kind'],
    resources=first.get('resources',{}),adapter_reload_generated_text=True,quality_acceptance_claimed=False)
(args.root/'training-verification.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(report),flush=True)
