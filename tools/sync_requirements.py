"""Index verbatim owner requirements without inferring successful acceptance."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent
DESTINATION = ROOT / 'docs/requirements/requirements.json'


def collect():
    records = []
    source = ROOT / 'docs/history/directives/MASTER_DIRECTIVE_2026-12-27.md'
    text = source.read_text(encoding='utf-8-sig')
    for section in re.split(r'(?m)^## ', text)[1:]:
        title, body = section.split('\n', 1)
        number = int(title.split('.', 1)[0])
        line=text[:text.index('## '+title)].count('\n')+1
        original = re.search(r'ORIGINAL CHECKLIST ITEM (\d+[AB]?)', title)
        for index, paragraph in enumerate(re.split(r'\n\s*\n', body.strip()), 1):
            if not paragraph.strip(): continue
            records.append(dict(id=f'M{number:02d}.{index:03d}',
                original_item=original[1] if original else None,
                reference=f'docs/history/directives/MASTER_DIRECTIVE_2026-12-27.md:{line}',
                section=title, description=paragraph.strip()))
    for number, line in enumerate((ROOT/'docs/history/root/RELEASE_CHECKLIST.md').read_text(encoding='utf-8').splitlines(), 1):
        match=re.match(r'- \[([ x])\] (.+)', line)
        if not match: continue
        description=match[2]
        prefix=re.match(r'([ABC]\d+)\b', description)
        identifier='LEGACY-'+(prefix[1] if prefix else hashlib.sha256(description.encode()).hexdigest()[:12])
        records.append(dict(id=identifier, original_item=None,
            reference=f'docs/history/root/RELEASE_CHECKLIST.md:{number}', section='Original release checklist',
            description=description, legacy_checked=match[1]=='x'))
    return records


def sync():
    old=json.loads(DESTINATION.read_text(encoding='utf-8')) if DESTINATION.exists() else {}
    previous={item['id']:item for item in old.get('requirements',[])}
    records=[]
    for definition in collect():
        item=dict(dependencies=[], implementation_status='NOT STARTED',
                  verification_status='UNVERIFIED', source_files=[], tests=[], evidence=[],
                  limitations=[], blockers=[], next_action='Inspect existing code and evidence for this requirement.',
                  release_implications='Open until applicable acceptance evidence is recorded.')
        item.update(previous.pop(definition['id'],{}));item.update(definition)
        records.append(item)
    removed=[identifier for identifier in previous if re.match(r'^(?:M\d{2}\.|LEGACY-)',identifier)]
    if removed: raise RuntimeError('Requirements disappeared; reconcile explicitly: '+', '.join(removed))
    records.extend(previous.values())  # Preserve separately authored additive requests.
    result={'schema':1,'authority':['GOAL.md','docs/history/root/RELEASE_CHECKLIST.md','docs/history/directives/FULL_SPECTRUM_REQUIREMENTS.md',
                                  'docs/history/directives/MASTER_DIRECTIVE_2026-12-27.md'],
            'note':'Acceptance status lives here; verbatim source requirements remain binding. Legacy checked flags are historical, not new verification.',
            'requirements':records}
    temp=DESTINATION.with_suffix('.partial')
    temp.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8');temp.replace(DESTINATION)
    print(f'{len(records)} requirements indexed; existing status/evidence preserved.')


if __name__=='__main__': sync()
