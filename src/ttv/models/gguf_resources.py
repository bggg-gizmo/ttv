"""Validate model-set storage independently from CPU loading suitability."""
import os,re,struct
from pathlib import Path
GIB=1024**3

def model_files(first):
    first=Path(first);match=re.fullmatch(r'(.+)-00001-of-(\d{5})\.gguf',first.name)
    if '-of-' in first.stem and not match:raise ValueError('Load the first numbered GGUF shard')
    count=int(match[2]) if match else 1
    if count<1:raise ValueError('Invalid GGUF shard count')
    files=[first.with_name(f'{match[1]}-{i:05d}-of-{count:05d}.gguf') for i in range(1,count+1)] if match else [first]
    for path in files:
        if not path.is_file():raise ValueError('Missing GGUF shard: '+path.name)
        with path.open('rb') as stream:header=stream.read(24)
        if len(header)!=24 or header[:4]!=b'GGUF' or struct.unpack_from('<I',header,4)[0] not in (2,3):raise ValueError('Invalid GGUF header: '+path.name)
    return files

def memory_status():
    if os.name!='nt':return {}
    import ctypes
    class Status(ctypes.Structure):
        _fields_=[('length',ctypes.c_uint32),('load',ctypes.c_uint32)]+[(name,ctypes.c_uint64) for name in ('total','available','page_total','page_available','virtual_total','virtual_available','extended')]
    status=Status();status.length=ctypes.sizeof(status)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):raise OSError('Cannot determine CPU memory availability')
    return dict(physical_bytes=status.total,available_bytes=status.available)

def load_plan(first):
    files=model_files(first);size=sum(p.stat().st_size for p in files);memory=memory_status()
    # No aggregate import-size cap. Loading has a separate conservative baseline
    # check; mmap is retained, and this estimate never claims measured suitability.
    estimate=size+GIB
    if memory and estimate>memory['physical_bytes']-2*GIB:raise MemoryError('Selected model weights plus minimum runtime/OS reserves exceed physical RAM. Import is preserved; choose a compatible quantization or explicitly supported larger-model engine.')
    if memory and memory['available_bytes']<512*1024**2:raise MemoryError('Not enough available RAM to start safely; close other applications and retry. Model selection and files are preserved.')
    return dict(model_bytes=size,shards=len(files),minimum_estimated_runtime_bytes=estimate,**memory,suitability_measured=False)


# Keep the reference 7B path unchanged. The exact 27B Heretic configuration
# trades CPU throughput for lower initialization/compute-buffer overhead.
def cpu_launch_flags(model_id):
    if model_id == 'qwen35-27b-uncensored-iq3xxs':
        return ['--batch-size','32','--ubatch-size','32','--no-repack']
    return ['--batch-size','128']


THINKING_MODELS=('qwen35-27b-uncensored-iq3xxs','coder-7b-unrestricted')


def split_thinking_control(text):
    """Return (thinking preference or None, remaining prompt) for explicit commands."""
    text=str(text)
    match=re.match(r'^\s*/(no_think|think)(?=\s|$)\s*',text)
    if match:return match.group(1)=='think',text[match.end():]
    match=re.search(r'\n[ \t]*/(no_think|think)[ \t]*\Z',text)
    if match:return match.group(1)=='think',text[:match.start()]
    return None,text


def prepare_reasoning_messages(model_id, messages, thinking_enabled=True):
    """Apply the saved preference, overridden by the last user's explicit command.

    Do not mutate stored conversation text or leak earlier slash controls into
    the model template. Unsupported models retain their normal prompt behavior.
    """
    if model_id not in THINKING_MODELS:
        return messages,False
    users=[i for i,item in enumerate(messages) if item.get('role')=='user']
    disabled=not bool(thinking_enabled)
    if not users:return messages,disabled
    prepared=list(messages)
    for i in users:
        preference,stripped=split_thinking_control(messages[i].get('content',''))
        if preference is None:continue
        if i==users[-1]:
            if not stripped.strip():raise ValueError('Set a standalone thinking command in the conversation, or follow it with a message.')
            disabled=not preference
        prepared[i]=dict(messages[i],content=stripped)
    return prepared,disabled


def reasoning_launch_flags(model_id, max_tokens, thinking_disabled=False):
    """Reserve final-answer capacity inside the selected 27B total reply budget."""
    if thinking_disabled and model_id in ('qwen35-27b-uncensored-iq3xxs','coder-7b-unrestricted'):
        return ['--reasoning','off','--chat-template-kwargs','{"enable_thinking":false}']
    if model_id == 'qwen35-27b-uncensored-iq3xxs':
        return ['--reasoning-budget',str(max(1,int(max_tokens)//2))]
    return []
