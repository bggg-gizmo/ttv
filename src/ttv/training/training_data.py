"""Validated portable training datasets, separate from retrieval knowledge."""
import hashlib,json,uuid
from pathlib import Path
from ttv.agents.local_agents import atomic


def normalize(record):
    if not isinstance(record,dict):raise ValueError('Each training example must be an object')
    if isinstance(record.get('text'),str) and record['text'].strip():return {'text':record['text']}
    if isinstance(record.get('prompt'),str) and isinstance(record.get('completion'),str):
        record={'messages':[{'role':'user','content':record['prompt']},{'role':'assistant','content':record['completion']}]}
    messages=record.get('messages')
    if not isinstance(messages,list) or not messages:raise ValueError('Provide text, prompt/completion or messages')
    clean=[]
    for message in messages:
        if not isinstance(message,dict) or message.get('role') not in ('system','user','assistant') or not isinstance(message.get('content'),str) or not message['content'].strip():
            raise ValueError('Messages require a supported role and nonempty text')
        clean.append({'role':message['role'],'content':message['content']})
    if not any(m['role']=='assistant' for m in clean):raise ValueError('Chat training examples need an assistant target')
    return {'messages':clean}


def read_examples(path):
    path=Path(path)
    if path.stat().st_size>20*1024**2:raise ValueError('Dataset import limit is 20 MiB')
    text=path.read_text(encoding='utf-8-sig')
    if path.suffix.lower() in ('.txt','.md'):
        if not text.strip():raise ValueError('Empty training document')
        # Preserve all text in bounded records; token truncation is reported by training.
        records=[{'text':text[i:i+4096]} for i in range(0,len(text),4096) if text[i:i+4096].strip()]
    elif path.suffix.lower()=='.jsonl':records=[json.loads(line) for line in text.splitlines() if line.strip()]
    elif path.suffix.lower()=='.json':
        value=json.loads(text);records=value if isinstance(value,list) else value.get('records',[value])
    else:raise ValueError('Choose JSONL, JSON, TXT or Markdown training data')
    if not 1<=len(records)<=10000:raise ValueError('Use 1–10,000 examples')
    return [normalize(r) for r in records]


class DatasetStore:
    def __init__(self,root):self.root=Path(root);self.root.mkdir(parents=True,exist_ok=True)
    def list(self):return [json.loads(p.read_text(encoding='utf-8')) for p in sorted(self.root.glob('*/dataset.json'))]
    def create(self,records,name,parent=None):
        if not isinstance(records,list) or not 1<=len(records)<=10000:raise ValueError('Use 1–10,000 examples')
        clean=[normalize(record) for record in records]
        text=''.join(json.dumps(record,ensure_ascii=False)+'\n' for record in clean)
        if len(text.encode('utf-8'))>20*1024**2:raise ValueError('Dataset limit is 20 MiB')
        if parent:self.path(parent)  # Validate lineage before creating a new version.
        identifier=uuid.uuid4().hex;folder=self.root/identifier;folder.mkdir()
        target=folder/'train.jsonl';target.write_text(text,encoding='utf-8')
        card=dict(id=identifier,name=str(name).strip() or 'Local training dataset',examples=len(clean),
            sha256=hashlib.sha256(target.read_bytes()).hexdigest(),source_kind='native dataset editor',
            parent_dataset=parent,format='validated text or chat JSONL',trained=False)
        atomic(folder/'dataset.json',card);return card
    def import_file(self,path,name=None):
        path=Path(path);records=read_examples(path);identifier=uuid.uuid4().hex;folder=self.root/identifier;folder.mkdir()
        target=folder/'train.jsonl';target.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in records),encoding='utf-8')
        card=dict(id=identifier,name=name or path.stem,examples=len(records),sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
            source_name=path.name,source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),format='validated text or chat JSONL',trained=False)
        atomic(folder/'dataset.json',card);return card
    def path(self,identifier):
        if len(identifier)!=32 or any(c not in '0123456789abcdef' for c in identifier):raise ValueError('Invalid dataset ID')
        folder=self.root/identifier;card=json.loads((folder/'dataset.json').read_text(encoding='utf-8'));target=folder/'train.jsonl'
        if hashlib.sha256(target.read_bytes()).hexdigest()!=card['sha256']:raise ValueError('Dataset changed; re-import to record its new provenance')
        return target
