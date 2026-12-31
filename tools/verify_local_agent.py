"""Actual local-model website task in a caller-selected development test workspace."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent));sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from ttv.agents.local_agents import AgentLibrary,WorkspaceBroker

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--root',type=Path,required=True)
parser.add_argument('--model',default='coder-3b')
args=parser.parse_args()
workspace=args.root/'workspace';workspace.mkdir(parents=True,exist_ok=True)
library=AgentLibrary(args.root/'agents')
agent=library.save(dict(name='Local website acceptance',model=args.model,mode='task',
    instructions='Follow the JSON tool protocol. Produce complete concise code, not pseudocode.'))
result=library.run(agent,
    'Use write_file to create index.html: a complete standalone HTML page with heading BGGG, inline CSS, '
    'a button and inline JavaScript that increments a visible counter when clicked. Then return your answer.',
    WorkspaceBroker(workspace,['read','write']),lambda f,m:print(m.encode('ascii','replace').decode(),flush=True),
    lambda:False,rounds=6,expectations=[dict(path='index.html',contains='BGGG')])
path=workspace/'index.html'
source=path.read_text(encoding='utf-8') if path.is_file() else ''
checks={name:name in source.lower() for name in ('<html','<button','<script','<style')}
report=dict(model=args.model,task_status=result['status'],file_check=result.get('verified',False),structure=checks,
            output_bytes=path.stat().st_size if path.is_file() else 0,
            browser_execution_verified=False)
target=args.root/'acceptance.json';target.write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
raise SystemExit(0 if report['file_check'] and all(checks.values()) else 1)
