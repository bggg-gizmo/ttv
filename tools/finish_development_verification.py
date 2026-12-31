"""Finish an already-running model check, then stage/verify a development build.

No release is created. Run from CMD with the project's Python 3.11.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time
import zipfile

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from ttv.core.execution_journal import ExecutionJournal

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--portable',type=Path,required=True)
parser.add_argument('--base',type=Path,required=True)
parser.add_argument('--image-source',type=Path)
parser.add_argument('--image-workflows',nargs='*',choices=['multi','outpaint','cancel','failure','inpaint'],default=[])
args=parser.parse_args()
if args.image_workflows and not args.image_source:parser.error('--image-workflows requires --image-source')
journal=ExecutionJournal(ROOT/'.private/development-journal')
deadline=time.monotonic()+3600
while True:
    matches=[record for record in journal.records() if record['label']=='frozen-flux-reference-edit']
    if not matches:raise RuntimeError('The authorized reference-edit operation was not recorded')
    operation=matches[-1]
    if operation['state']!='RUNNING':break
    if time.monotonic()>deadline:raise TimeoutError('Reference edit did not finish; build preserved')
    time.sleep(2)
if operation['state']!='SUCCEEDED':raise RuntimeError('Reference edit failed; inspect its private receipt before rebuilding')

commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
exe=args.portable/'app/BGGremlin-TTV.exe'
record=journal.run('M85','final-development-build-'+commit[:7],
    [sys.executable,str(ROOT/'tools/build_portable.py'),'--base',str(args.base.resolve()),
     '--out',str(exe.parent),'--reuse-runtime'],cwd=ROOT,artifacts=[exe])
if record['state']!='SUCCEEDED':raise RuntimeError('Development build failed')
destination=args.portable/'verification'/(commit[:7]+'-final')
report=destination/'packaged-studio-verification.json'
record=journal.run('M87','final-packaged-check-'+commit[:7],
                   [str(exe),'--ttv-studio-check',str(destination)],cwd=ROOT,timeout=900,artifacts=[report])
if record['state']!='SUCCEEDED' or not json.loads(report.read_text())['ok']:
    raise RuntimeError('Packaged development check failed')
if args.image_source:
    image_destination=destination/'native-image'
    image_report=image_destination/'image-verification.json'
    record=journal.run('M24','frozen-native-image-'+commit[:7],
        [str(exe),'--ttv-image-check',str(image_destination),str(args.image_source.resolve())],cwd=ROOT,timeout=1200,
        artifacts=[image_report,image_destination/'image.png'])
    if record['state']!='SUCCEEDED' or not json.loads(image_report.read_text())['ok']:
        raise RuntimeError('Frozen native Image Studio check failed')
    for scenario in args.image_workflows:
        scenario_destination=destination/('native-'+scenario)
        scenario_report=scenario_destination/'image-workflow-verification.json'
        record=journal.run('M24','frozen-image-'+scenario+'-'+commit[:7],
            [str(exe),'--ttv-image-workflow-check',str(scenario_destination),str(args.image_source.resolve()),scenario],
            cwd=ROOT,timeout=1200,artifacts=[scenario_report])
        if record['state']!='SUCCEEDED' or not json.loads(scenario_report.read_text())['ok']:
            raise RuntimeError('Frozen Image Studio '+scenario+' check failed')
archive=args.portable/'source'/('TTV-source-development-'+commit[:7]+'.zip')
archive.parent.mkdir(parents=True,exist_ok=True)
record=journal.run('M88','development-source-snapshot-'+commit[:7],
    ['git','archive','--format=zip','--output='+str(archive),commit],cwd=ROOT,artifacts=[archive])
if record['state']!='SUCCEEDED':raise RuntimeError('Source snapshot failed')
with zipfile.ZipFile(archive) as bundle:
    if bundle.testzip() is not None:raise RuntimeError('Source archive CRC check failed')
status=dict(development_only=True,release_approved=False,source_commit=commit,
            reference_edit='passed; inspect its PNG for visual quality',packaged_check='passed',
            source_archive=archive.name,exe=exe.name,
            remaining_scope='See GOAL.md, docs/history/root/RELEASE_CHECKLIST.md and docs/requirements/requirements.json')
if args.image_source:status['native_image_check']='passed'
if args.image_workflows:status['native_image_workflows']=args.image_workflows
target=args.portable/'verification/development-verification-latest.json'
temporary=target.with_suffix('.partial')
temporary.write_text(json.dumps(status,indent=2)+'\n');temporary.replace(target)
print(json.dumps(status,indent=2))
