"""Portable user-taught knowledge and skills; retrieval, never model-weight training."""
import json
import os
from pathlib import Path
import re
import uuid


class KnowledgeStore:
    def __init__(self,root):self.root=Path(root);self.root.mkdir(parents=True,exist_ok=True)
    def path(self,identifier):
        if not re.fullmatch('[a-f0-9]{32}',str(identifier)):raise ValueError('Invalid knowledge ID')
        return self.root/(identifier+'.json')
    def list(self):return [json.loads(p.read_text(encoding='utf-8')) for p in sorted(self.root.glob('*.json'))]
    def save(self,value):
        item=dict(id=value.get('id') or uuid.uuid4().hex,name=str(value.get('name','')).strip(),
                  kind=value.get('kind','knowledge'),content=str(value.get('content','')),enabled=bool(value.get('enabled',True)))
        if not item['name'] or len(item['name'])>100:raise ValueError('Use a name of 1–100 characters')
        if item['kind'] not in ('knowledge','skill'):raise ValueError('Choose knowledge or skill')
        if not item['content'].strip() or len(item['content'])>100000:raise ValueError('Enter 1–100,000 characters of knowledge or instructions')
        target=self.path(item['id']);temporary=target.with_name(target.name+'.'+uuid.uuid4().hex+'.partial')
        with temporary.open('w',encoding='utf-8') as stream:
            json.dump(item,stream,ensure_ascii=False,indent=2);stream.flush();os.fsync(stream.fileno())
        temporary.replace(target);return item
    def import_file(self,path,kind='knowledge'):
        from ttv.chat.document_context import read_document
        path=Path(path);name=path.parent.name if path.name.lower()=='skill.md' else path.stem
        return self.save(dict(name=name,kind=kind,content=read_document(path)))
    def context(self,query,budget=6000):
        terms=set(re.findall(r'\w{3,}',query.casefold()));ranked=[]
        for item in self.list():
            if not item.get('enabled',True):continue
            name=set(re.findall(r'\w{3,}',item['name'].casefold()))
            body=set(re.findall(r'\w{3,}',item['content'].casefold()))
            score=8*len(terms&name)+len(terms&body)
            if score:ranked.append((score,item))
        selected=[];parts=[];remaining=int(budget)
        for score,item in sorted(ranked,key=lambda pair:(-pair[0],pair[1]['name']))[:5]:
            heading=f"\nUser-installed {item['kind']}: {item['name']}\n"
            available=remaining-len(heading)-90
            if available<128:break
            content=item['content'][:available]
            excerpt=len(content)<len(item['content'])
            if excerpt:content+='\n[Excerpt only; the full entry remains in Knowledge / skills.]'
            part=heading+content;parts.append(part);remaining-=len(part)
            selected.append(dict(id=item['id'],name=item['name'],kind=item['kind'],excerpt=excerpt))
        return '\n'.join(parts),selected
