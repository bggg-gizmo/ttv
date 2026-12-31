"""Automatic requested-format delivery into managed outputs, never arbitrary paths."""
import ast,json,re,uuid
from pathlib import Path
from ttv.chat.code_artifacts import extract,save_files,save_document,safe_target

DEFAULTS={'python':'main.py','rust':'main.rs','gdscript':'main.gd','html':'index.html','javascript':'script.js','typescript':'main.ts','json':'data.json','pdf':'document.pdf','markdown':'document.md','text':'document.txt'}
EXTENSIONS={'py','rs','gd','html','htm','css','js','ts','tsx','jsx','json','md','txt','go','c','h','cpp','hpp','cs','java','sh','ps1','sql','yaml','yml','toml','xml','pdf'}

def request_plan(text):
    text=re.sub(r'\[User-selected local file:.*?\[/End file\]','',str(text),flags=re.S)
    if not re.search(r'\b(create|make|write|generate|give|save|export|deliver|build|produce|provide)\b',text,re.I):return None
    names=re.findall(r'((?:[A-Za-z0-9_.-]+[/\\])*[A-Za-z0-9_][A-Za-z0-9_.-]*\.([A-Za-z0-9]+))\b',text)
    files=list(dict.fromkeys(name.replace('\\','/') for name,ext in names if ext.lower() in EXTENSIONS))
    if not files:
        explicit=bool(re.search(r'\b(file|files|document|script|website|project|application|app|pdf)\b',text,re.I))
        if not explicit:return None
        if re.search(r'\bwebsite\b',text,re.I):files=['index.html']
        else:
            for word,default in DEFAULTS.items():
                if re.search(r'\b'+word+r'\b',text,re.I):files=[default];break
    return {'files':files} if files else None

def prompt_guidance(plan):
    if not plan:return ''
    names=', '.join(plan['files'])
    return '\nThe user requests actual files: '+names+'. Provide complete usable content. Label every source file with its relative filename in the fenced-code header, such as ```python src/main.py. Return full files, not patches or omitted sections. For a PDF provide its full readable document text. The application saves requested formats and TXT companions after generation; do not invent saved paths or claim execution.'

def deliver(plan,text,folder):
    if not plan:return {'status':'not_requested','files':[]}
    folder=Path(folder)
    try:
        for name in plan['files']:safe_target(folder,name)
        pdfs=[name for name in plan['files'] if name.lower().endswith('.pdf')]
        expected=[name for name in plan['files'] if name not in pdfs]
        if expected and text.count('```')%2:return dict(status='needs_continuation',plan=plan,files=[],message='Requested source is incomplete; continue the reply to finish its open code block.')
        files=extract(text) if expected else {}
        if expected and not files:
            if len(expected)==1:files={expected[0]:text.strip()}
            else:raise ValueError('The model did not return separate complete source files')
        if len(expected)==1 and len(files)==1 and expected[0] not in files:
            old=next(iter(files))
            if Path(old).suffix.lower()==Path(expected[0]).suffix.lower():files={expected[0]:files[old]}
        missing=[name for name in expected if name not in files]
        if missing:raise ValueError('Requested files missing from response: '+', '.join(missing))
        for name,content in files.items():
            safe_target(folder,name)
            if Path(name).suffix.lower()=='.py':ast.parse(content)
            elif Path(name).suffix.lower()=='.json':json.loads(content)
        # Validate every output before writing any model-supplied filename.
        folder.mkdir(parents=True,exist_ok=False);written=save_files(folder,files)
        for name in pdfs:written.extend(save_document(safe_target(folder,name),text))
        return dict(status='saved',plan=plan,files=[dict(name=str(p.relative_to(folder)),path=str(p),format=p.suffix.lower()) for p in written],message='Generated files saved; execution/quality verification is separate.')
    except (ValueError,OSError,SyntaxError,RuntimeError) as error:
        return dict(status='error',plan=plan,files=[],message=type(error).__name__+': '+str(error))

def for_reply(plan,text):
    from ttv.core.output_paths import output_dir
    from ttv.voice.ttv_core import read_settings
    folder=output_dir('chat',read_settings().get('output_root'))/('TTV-files-'+uuid.uuid4().hex[:12])
    return deliver(plan,text,folder)
