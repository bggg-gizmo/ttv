"""Run an operator-authorized development command with durable local receipts."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent));sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from ttv.core.execution_journal import ExecutionJournal

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--root',default='.private/development-journal')
parser.add_argument('--requirement',required=True)
parser.add_argument('--label',required=True)
parser.add_argument('--timeout',type=float)
parser.add_argument('--artifact',action='append',default=[])
parser.add_argument('command',nargs=argparse.REMAINDER)
args=parser.parse_args()
command=args.command[1:] if args.command[:1]==['--'] else args.command
if not command:parser.error('a command is required after --')
record=ExecutionJournal(args.root).run(args.requirement,args.label,command,
                                      timeout=args.timeout,artifacts=args.artifact)
print(json.dumps(record,indent=2))
raise SystemExit(0 if record['state']=='SUCCEEDED' else (record['exit_code'] or 1))
