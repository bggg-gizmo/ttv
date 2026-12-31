"""One real, bounded reply measurement using an existing installed local model."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent));sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from ttv.chat.persona_chat import complete

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--out',type=Path,required=True)
parser.add_argument('--model',default='coder-3b')
parser.add_argument('--paired',action='store_true',help='Measure cold and reused requests within one owned turn')
args=parser.parse_args()
def measure():
    result=complete([dict(role='system',content='Answer concisely.'),dict(role='user',content='Explain the purpose of a unit test in two short sentences.')],
        args.model,lambda f,m:print(m,flush=True),lambda:False,max_tokens=96,context_tokens=2048,temperature=.1,return_metadata=True)
    return dict(model=args.model,method='Actual local CPU completion; no generated content included in measurement receipt',
        performance=result['performance'],usage=result['usage'],context=result['context'],reply_nonempty=bool(result['text'].strip()))
if args.paired:
    from ttv.models.gguf_session import turn_session
    with turn_session():report=dict(cold=measure(),reused=measure(),scope='Same model/context within one owned turn; includes normal backend prompt caching')
else:report=measure()
args.out.parent.mkdir(parents=True,exist_ok=True);args.out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report),flush=True)
