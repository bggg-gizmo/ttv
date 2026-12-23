"""Extract generated website/code files without executing them or accepting paths."""
import re


def extract(text):
    defaults={"html":"index.html","htm":"index.html","css":"styles.css","javascript":"script.js","js":"script.js","python":"main.py","py":"main.py","json":"data.json","":"code.txt"}
    allowed={"html","htm","css","js","py","json","md","txt"};files={}
    blocks=list(re.finditer(r"```([^\n]*)\n(.*?)```",text,re.S))
    html_text="\n".join(m[2] for m in blocks if m[1].strip().lower().startswith("html"))
    references=re.findall(r'(?:href|src)=[\"\']([A-Za-z0-9_.-]+\.(?:css|js))[\"\']',html_text,re.I)
    previous_end=0
    for number,match in enumerate(blocks,1):
        info=match[1].strip();language=info.split()[0].lower() if info else ""
        preceding=text[max(previous_end,match.start()-180):match.start()]
        previous_end=match.end()
        candidates=re.findall(r'([A-Za-z0-9_][A-Za-z0-9_.-]*\.(?:html?|css|js|py|json|md|txt))',info+"\n"+preceding,re.I)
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
