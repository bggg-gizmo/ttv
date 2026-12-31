"""Read only a file the desktop user explicitly selects for a local chat turn."""
import json
from pathlib import Path

SUPPORTED={".pdf",".json",".txt",".md",".py",".js",".ts",".html",".css",".csv",".xml",".yaml",".yml",".rs",".gd",".go",".c",".h",".cpp",".hpp",".cs",".java",".sh",".ps1",".toml"}

def read_document(path):
    path=Path(path)
    if not path.is_file() or path.suffix.lower() not in SUPPORTED:
        raise ValueError("Choose a local PDF, JSON, text or code file")
    if path.stat().st_size>20*1024**2:
        raise ValueError("Choose a document smaller than 20 MiB")
    if path.suffix.lower()==".pdf":
        from pypdf import PdfReader
        reader=PdfReader(str(path),strict=False)
        if reader.is_encrypted:raise ValueError("Unlock the PDF before attaching it")
        content="\n".join((page.extract_text() or "") for page in reader.pages[:40])
        if not content.strip():raise ValueError("This PDF has no extractable text; a scanned PDF needs OCR")
    else:
        content=path.read_text(encoding="utf-8-sig",errors="replace")
        if path.suffix.lower()==".json":json.loads(content)
    if len(content)>50000:content=content[:50000]+"\n[Document truncated at 50,000 characters]"
    return f"\n\n[User-selected local file: {path.name}]\n{content}\n[/End file]"
