"""Extract generated website/code files without executing them or accepting paths."""
import re
from pathlib import Path


def extract(text):
    defaults={"html":"index.html","htm":"index.html","css":"styles.css","javascript":"script.js","js":"script.js","python":"main.py","py":"main.py","json":"data.json","":"code.txt"}
    defaults.update(rust='main.rs',rs='main.rs',gdscript='main.gd',gd='main.gd',
        typescript='main.ts',ts='main.ts',tsx='main.tsx',jsx='main.jsx',go='main.go',
        c='main.c',cpp='main.cpp',csharp='main.cs',java='Main.java',bash='script.sh',
        sh='script.sh',powershell='script.ps1',sql='query.sql',yaml='config.yaml',toml='config.toml')
    allowed={"html","htm","css","js","py","json","md","txt","rs","gd","ts","tsx","jsx",
             "go","c","h","cpp","hpp","cs","java","sh","ps1","sql","yaml","yml","toml","xml"};files={}
    blocks=list(re.finditer(r"```([^\n]*)\n(.*?)```",text,re.S))
    html_text="\n".join(m[2] for m in blocks if m[1].strip().lower().startswith("html"))
    references=re.findall(r'(?:href|src)=[\"\']([A-Za-z0-9_.-]+\.(?:css|js))[\"\']',html_text,re.I)
    previous_end=0
    for number,match in enumerate(blocks,1):
        info=match[1].strip();language=info.split()[0].lower() if info else ""
        preceding=text[max(previous_end,match.start()-180):match.start()]
        previous_end=match.end()
        candidates=re.findall(r'([A-Za-z0-9_][A-Za-z0-9_.-]*\.(?:'+ '|'.join(sorted(allowed,key=len,reverse=True))+r'))\b',info+"\n"+preceding,re.I)
        filename=candidates[-1] if candidates else defaults.get(language,f"code-{number}.txt")
        if not candidates and language in ("css","javascript","js"):
            extension="css" if language=="css" else "js"
            filename=next((r for r in references if r.endswith("."+extension)),filename)
        if filename.rsplit(".",1)[-1].lower() not in allowed:continue
        files[filename]=match[2]
    if not files:
        start=re.search(r"<!doctype\s+html|<html\b",text,re.I)
        if start:files["index.html"]=text[start.start():]
    return files


def save_files(folder,files):
    """Write native text formats and an explicit plain-text partner; never execute."""
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True);written=[]
    for name,content in files.items():
        if Path(name).name!=name or '/' in name or '\\' in name or ':' in name:
            raise ValueError('Artifact names must be plain filenames')
        target=folder/name
        partner=target.with_name(target.name+'.txt') if target.suffix.lower()!='.txt' else target
        if target.exists() or (partner!=target and partner.exists()):
            raise FileExistsError('An artifact already exists: '+name)
        target.write_text(content,encoding='utf-8');written.append(target)
        if partner!=target:partner.write_text(content,encoding='utf-8');written.append(partner)
    return written


def save_document(path,text):
    """Explicit native PDF or text export, with readable text alongside binary PDF."""
    path=Path(path)
    if path.suffix.lower() not in ('.pdf','.txt','.md'):raise ValueError('Choose PDF, TXT or Markdown')
    partner=path.with_name(path.name+'.txt') if path.suffix.lower()!='.txt' else path
    if path.exists() or (partner!=path and partner.exists()):raise FileExistsError('Choose a new artifact filename')
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.suffix.lower()=='.pdf':
        import os
        from PySide6.QtGui import QPdfWriter,QTextDocument,QFont,QFontDatabase
        if not QFontDatabase.families():
            QFontDatabase.addApplicationFont(str(Path(os.environ.get('SystemRoot','C:/Windows'))/'Fonts/segoeui.ttf'))
        families=QFontDatabase.families()
        if not families:raise RuntimeError('No usable font is available for PDF export')
        writer=QPdfWriter(str(path));writer.setResolution(96)
        document=QTextDocument();document.setDefaultFont(QFont('Segoe UI' if 'Segoe UI' in families else families[0],10));document.setPlainText(text)
        document.print_(writer)
        del writer
        if not path.is_file() or not path.read_bytes().startswith(b'%PDF-'):raise RuntimeError('PDF export failed')
    else:path.write_text(text,encoding='utf-8')
    if partner!=path:partner.write_text(text,encoding='utf-8')
    return [path] if partner==path else [path,partner]
