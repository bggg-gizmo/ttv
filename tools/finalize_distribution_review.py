"""Evidence-only, resumable release preparation. Never executes or publishes TTV."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools.release_evidence import EXE_SHA, SOURCE, GATES, EvidenceError, read, require, resolve, sha

EXPECTED_NAMES={
 'TTV-update-9c5aeda.zip.part01','TTV-update-9c5aeda.json','Bootstrap-TTV.ps1',
 'Restore-TTV.ps1','distribution.json','model-dependencies-9c5aeda.json',
 'distribution-9c5aeda.json','RELEASE_NOTES_9c5aeda.md','RELEASE_REVIEW_9c5aeda.md',
 'ISSUE_5_UPDATE_DRAFT.md','SHA256SUMS.txt'}
SECTION='Prepared 9c5aeda public distribution review'

def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':')).encode()

def atomic(path,data):
    path=Path(path);temporary=path.with_name(path.name+'.review-partial')
    temporary.write_bytes(data);temporary.replace(path)

def json_write(path,value):atomic(path,json.dumps(value,indent=2,ensure_ascii=False).encode()+b'\n')

def preserve(state,paths):
    folder=state/'history';folder.mkdir(exist_ok=True)
    for path in paths:
        path=Path(path)
        if path.is_file():
            target=folder/(sha(path)+'--'+path.name)
            if not target.exists():target.write_bytes(path.read_bytes())

def replace_section(text,heading,body):
    pattern=re.compile(r'(?ms)^## '+re.escape(heading)+r'\s*\n.*?(?=^## |\Z)')
    return pattern.sub('',text).rstrip()+'\n\n## '+heading+'\n\n'+body.rstrip()+'\n'

def inventory(stage):
    files={p.name:p for p in Path(stage).iterdir() if p.is_file()}
    require(set(files)==EXPECTED_NAMES,'Unexpected staged file set: '+repr(set(files)^EXPECTED_NAMES))
    return {name:dict(bytes=p.stat().st_size,sha256=sha(p)) for name,p in sorted(files.items())}

def verify_checksums(stage):
    stage=Path(stage);actual=inventory(stage);seen={}
    for line in (stage/'SHA256SUMS.txt').read_text(encoding='utf-8-sig').splitlines():
        digest,name=line.split('  ',1)
        require(re.fullmatch('[0-9a-f]{64}',digest) is not None,'Malformed checksum')
        require(name==Path(name).name and name not in seen and name!='SHA256SUMS.txt','Unsafe/duplicate checksum entry')
        require(name in actual and actual[name]['sha256']==digest,'Staged checksum mismatch: '+name)
        seen[name]=digest
    require(set(seen)==EXPECTED_NAMES-{'SHA256SUMS.txt'},'Checksum coverage incomplete')
    return actual

def render_review(stage,body):
    """List live assets, avoiding self-hash cycles for the review and sums file."""
    stage=Path(stage);names=sorted(EXPECTED_NAMES)
    checksum_bytes=sum(64+2+len(n.encode())+1 for n in names if n!='SHA256SUMS.txt')
    own_bytes=0
    for _ in range(12):
        rows=[]
        for name in names:
            if name=='RELEASE_REVIEW_9c5aeda.md':size=own_bytes;digest='See SHA256SUMS.txt; self-hash is not embedded here'
            elif name=='SHA256SUMS.txt':size=checksum_bytes;digest='Verified in the external finalization receipt; excludes itself'
            else:
                p=stage/name;size=p.stat().st_size;digest=sha(p)
            rows.append(f'| `{name}` | {size} | {digest} |')
        text=body+'\n\n## Current staged assets\n\n| File | Bytes | SHA-256 / verification |\n| --- | ---: | --- |\n'+'\n'.join(rows)+'\n'
        size=len(text.encode())
        if size==own_bytes:return text
        own_bytes=size
    raise EvidenceError('Review byte-size table did not stabilize')

def safe_files(root):
    root=Path(root)
    for directory,folders,files in os.walk(root,followlinks=False):
        folders[:]=[n for n in folders if not (Path(directory)/n).lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT]
        for name in files:
            p=Path(directory)/name
            if not p.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:yield p

def integrity(root,owner,stage,evidence):
    state=root/'.private/release-9c5aeda';install=root.parent/'ttv-distribution-9c5aeda-isolated'
    require(sha(owner)==EXE_SHA and sha(install/'app/BGGremlin-TTV.exe')==EXE_SHA,'Executable identity changed')
    original=read(state/'validation.json');audit=read(state/'cache-audit.json');fat=read(state/'fat32-update.json')
    require(audit==original['cache_audit'] and audit.get('ok') is True and audit['entry_count']==7575,'Archive audit mismatch')
    require(fat.get('ok') is True and fat.get('filesystem')=='FAT32' and fat.get('executable_sha256')==EXE_SHA,'FAT32 evidence mismatch')
    for component in audit['components']:
        manifest=read(root/'portable/distribution'/(component['name']+'.json'))
        require(manifest['archive_sha256']==component['archive_sha256'] and len(manifest['parts'])==component['parts_verified'],'Base component differs from audited archive')
    expected={x['file']:x['sha256'] for x in original['reconstructed_backend']}
    archived={}
    audit_inventory=state/'archive-inventory.json'
    if audit_inventory.exists():
        rows=read(audit_inventory)
        require(len(rows)==audit['entry_count'],'Archive inventory entry count mismatch')
        archived={x['path'].removeprefix('app/engines/gguf/'):x['sha256'] for x in rows
                  if x['path'].startswith('app/engines/gguf/') and Path(x['path']).suffix.lower() in ('.exe','.dll')}
    backend=[];engine=install/'app/engines/gguf'
    for path in safe_files(engine):
        if path.suffix.lower() not in ('.exe','.dll'):continue
        rel=path.relative_to(engine);other=owner.parent/'engines/gguf'/rel
        digest=sha(path);require(other.is_file() and sha(other)==digest,'Backend mismatch: '+str(rel))
        if archived:require(archived.get(str(rel).replace('\\','/'))==digest,'Backend differs from audited archive: '+str(rel))
        if path.name in expected:require(expected[path.name]==digest,'Backend differs from original validation: '+path.name)
        backend.append(dict(file=str(rel).replace('\\','/'),sha256=digest))
    require(set(expected)<={Path(x['file']).name for x in backend},'Original backend files missing')
    installed=read(install/'distribution-receipt.json')
    require(installed['source_commit']==SOURCE and installed['executable_sha256']==EXE_SHA and installed['integrity_verified'] is True,'Installed receipt mismatch')
    manifest=read(stage/'TTV-update-9c5aeda.json')
    require(len(manifest['parts'])==1,'Review expects the existing single update part')
    part=manifest['parts'][0];file=stage/part['name']
    require(file.stat().st_size==part['bytes']<=4294967295 and sha(file)==part['sha256']==manifest['archive_sha256'],'Prepared update bytes changed')
    return dict(owner_executable_sha256=sha(owner),reconstructed_executable_sha256=sha(install/'app/BGGremlin-TTV.exe'),
                backend=backend,archive_audit_sha256=sha(state/'cache-audit.json'),fat32_receipt_sha256=sha(state/'fat32-update.json'),
                installed_receipt_sha256=sha(install/'distribution-receipt.json'),base_archives_rehashed=False,
                base_archive_note='Existing successful audit reused; no complete reconstruction or archive rehash repeated')

def sanitized(value,root):
    if isinstance(value,dict):return {k:sanitized(v,root) for k,v in value.items()}
    if isinstance(value,list):return [sanitized(x,root) for x in value]
    if isinstance(value,str):
        for path,label in [(root.parent/'ttv-distribution-9c5aeda-isolated','<isolated-install>'),(root,'<repository>')]:value=value.replace(str(path),label)
        value=value.replace('G:\\TTV','<portable>')
        return re.sub(r'(?i)([A-Z]:[\\/]Users[\\/])[^\\/]+',r'\1<user>',value)
    return value

def finalize(root,owner,stage):
    root=Path(root).resolve();owner=Path(owner);stage=Path(stage);state=root/'.private/release-9c5aeda'
    for drive in {root.anchor,stage.anchor}:require(shutil.disk_usage(drive).free>=2*1024**3,'2 GiB reserve required')
    evidence=resolve(root)
    require(not (evidence.get('pending_executions') and not evidence['ok']),'; '.join(evidence['blockers']))
    require(not evidence['ok'] or set(evidence['selected'])==set(GATES),'Passing evidence must cover all six gates')
    proof=integrity(root,owner,stage,evidence)
    # Publication and subsequent requirement reconciliation supersede the
    # candidate generator. Never rewrite their status or immutable release files.
    index=read(root/'portable/distribution/distribution.json')
    if index.get('binary_publication_verified') is True:
        require(evidence['ok'],'Published validation no longer passes; preserve publication and investigate')
        prior=read(state/'review-current.json')
        require(prior.get('ok') is True,'Published candidate receipt is not passing')
        report_path=(root/index.get('publication_report','')).resolve()
        require(report_path.is_relative_to(root) and report_path.is_file(),'Published evidence reference is invalid')
        publication=read(report_path)
        require(publication.get('verified') is True and publication.get('application_source_commit')==SOURCE,
                'Published evidence identity differs')
        require(index.get('source_commit')==SOURCE and index.get('executable_sha256')==EXE_SHA,'Published index identity differs')
        actual=verify_checksums(stage)
        expected={n:dict(bytes=v['bytes'],sha256=v['sha256']) for n,v in publication.get('assets',{}).items()}
        require(actual==prior.get('assets')==expected,'Published asset bytes differ; refusing regeneration')
        return dict(prior,idempotent=True,published=True,publication_preserved=True,finalization_performed=False)
    source_files=['portable/Bootstrap-TTV.ps1','portable/Restore-TTV.ps1','portable/distribution/model-dependencies-9c5aeda.json','docs/distribution/RELEASE_NOTES_9c5aeda.md']
    regression_path=state/'finalization-regression.json'
    regression=read(regression_path) if regression_path.exists() else dict(ok=False,limitation='Targeted finalization checks pending')
    require(regression.get('ok') is True,'Targeted finalization regression evidence required')
    require(type(regression.get('tests_run')) is int and regression['tests_run']>0 and regression.get('failures')==0 and regression.get('errors')==0 and regression.get('passed')==regression['tests_run'],
            'Finalization regressions have unresolved failures')
    fingerprint=hashlib.sha256(canonical(dict(evidence=evidence,integrity=proof,regression=regression,tool=sha(Path(__file__)),
                            sources={p:sha(root/p) for p in source_files}))).hexdigest()
    record=state/'review-current.json'
    prior=read(record) if record.exists() else {}
    documents_current=bool(prior.get('generated_document_hashes')) and all((root/p).is_file() and sha(root/p)==h for p,h in prior.get('generated_document_hashes',{}).items())
    if prior.get('input_fingerprint')==fingerprint and documents_current:
        actual=verify_checksums(stage);require(actual==read(record)['assets'],'Previously finalized assets changed')
        return dict(read(record),idempotent=True)
    generated=['docs/benchmarks/distribution-9c5aeda.json','docs/distribution/RELEASE_REVIEW_9c5aeda.md','docs/distribution/ISSUE_5_UPDATE_DRAFT.md',
               'portable/distribution/distribution.json','RELEASE_CHECKLIST.md','docs/development/VERIFICATION.md']
    preserve(state,[state/'validation.json',state/'review-finalized.json',record,*[root/p for p in generated],*[p for p in stage.iterdir() if p.is_file() and p.suffix!='.part01']])
    gate_results={}
    for tag in GATES:
        if tag in evidence['selected']:
            gate_results[tag]=evidence['selected'][tag]['receipt']
        else:
            latest=next((a for a in reversed(evidence['attempts']) if a['gate']==tag),None)
            gate_results[tag]=dict(ok=False,status='BLOCKED',latest_attempt=latest)
    report=dict(ok=evidence['ok'],frozen=True,source_commit=SOURCE,executable_sha256=EXE_SHA,published=False,public_release_modified=False,
                owner_installation_unchanged=True,gate_evidence=evidence,integrity=proof,
                gates=gate_results,studio_entry_points=evidence['layout'],
                original_failed_validation_preserved=True,retrospective_journal_operations_created=False,
                acceptance_contract='Passing native gate AND independently observed exit zero, bound to the same receipt and executable',
                regression_tests=dict(distribution_fixtures_passed=6,unchanged_application_tests_reused=35,finalization=regression),
                clean_cache_installation_verified=False,
                limitations=['Fresh process is not controlled cold OS cache.','Exact model weights were shared read-only; unchanged runtime bytes used verified NTFS hard links.',
                             '18-studio startup/layout is not proof of all studio functionality.','Full peer provisioning, broader coding/agent/context quality and physical/mobile acceptance remain separate requirements.'])
    report=sanitized(report,root);json_write(root/generated[0],report)
    index=read(root/'portable/distribution/distribution.json');index.update(reconstruction_verified=True,packaged_verification_passed=evidence['ok'],
         binary_publication_verified=False,fresh_installation_verified=False,release_authorization='PENDING OWNER APPROVAL')
    json_write(root/'portable/distribution/distribution.json',index)
    table='| Gate | Native checks | Process completion | Fresh load seconds | Hot total seconds |\n| --- | --- | --- | ---: | ---: |\n'
    for tag in GATES:
        value=evidence['selected'].get(tag)
        if not value:
            table+=f'| {tag} | Evidence retained | BLOCKED: no accepted exit proof | — | — |\n'
            continue
        native=value['receipt'];process=value['provenance']['process'];fresh=native.get('fresh_process',{}).get('performance',{});hot=native.get('hot_reused',{}).get('performance',{})
        table+=f"| {tag} | PASS | observed exit {process['exit_code']} | {fresh.get('backend_start_seconds','—')} | {hot.get('total_seconds','—')} |\n"
    verdict='All six required native-plus-process gates passed.' if evidence['ok'] else 'BLOCKED: '+ '; '.join(evidence['blockers'])
    body=f'''# 9c5aeda release review — owner approval required

{verdict} No commit, push, upload, tag, public asset replacement or issue closure has been performed.

Source `{SOURCE}`, executable SHA-256 `{EXE_SHA}`. Both reconstructed and owner executables match. All 18 existing layout checks are reused. Original memory cancellation, missing-exit retry and subsequent successes remain separate, hash-bound attempts in [the official receipt](../benchmarks/distribution-9c5aeda.json).

{table}

The prior successful thinking receipt had no observed process exit code. It is retained as native evidence, not retrospectively labelled a successful execution. The additional thinking-only attempt is recorded with its actual native and process results. The non-thinking retry uses its hash-bound external process capture, without inventing a journal operation.

The two base archives remain unchanged. The update is applied last and the exact final EXE/source manifest is verified. Models and quantizations are unchanged. Fresh-process timing is not cold-cache timing. This round passed {regression.get('tests_run','fixture')} targeted checks (evidence/finalization and installer fixtures); 35 unchanged application regressions are retained, not rerun.

## Scope and remaining acceptance

Runtime/model input reuse and all historical evidence are preserved. No model download, rebuild or full installation copy occurred in this finalization round. Full studio functionality, empty-cache peer provisioning, broader coding/agent quality and physical/mobile acceptance are not implied. All original requirements remain binding.

## Publication steps — not executed

1. Owner reviews the local diff, exact staged files, checksums and remaining acceptance boundaries.
2. Only after explicit authorization, upload the new immutable update component and evidence to the existing release; preserve previous assets/tags.
3. Verify remote digests, then separately authorize/push the index, bootstrap/restorer, documentation and tests to main. No force push or paid Actions.
4. Verify public reconstruction, post the reviewed issue #5 update, and keep the issue open until public validation is complete.

The review cannot contain its own hash or the hash of a checksum file that hashes it. SHA256SUMS covers the ten other files; the external finalization receipt independently hashes all eleven, including SHA256SUMS itself.
'''
    issue=f'''# Issue #5 update — review draft, not posted

The corrected executable is `{EXE_SHA}`. {verdict} Original failed memory cancellation and the earlier thinking retry with unknown process exit remain preserved; no historical status or exit code was fabricated.

{table}

Owner installation and public assets are unchanged. Existing all-18-studio layout, FAT32 recovery and archive-audit evidence are reused. Fresh process is not controlled cold cache. Full product acceptance is not inferred. Issue #5 remains open pending explicit owner approval and verification of an actual public distribution update.
'''
    atomic(root/'docs/distribution/ISSUE_5_UPDATE_DRAFT.md',issue.encode())
    copies=source_files+['portable/distribution/distribution.json','portable/distribution/TTV-update-9c5aeda.json','docs/benchmarks/distribution-9c5aeda.json','docs/distribution/ISSUE_5_UPDATE_DRAFT.md']
    for source in copies:shutil.copy2(root/source,stage/Path(source).name)
    review=render_review(stage,body);atomic(stage/'RELEASE_REVIEW_9c5aeda.md',review.encode());atomic(root/'docs/distribution/RELEASE_REVIEW_9c5aeda.md',review.encode())
    sums=''.join(f'{sha(p)}  {p.name}\n' for p in sorted(stage.iterdir()) if p.is_file() and p.name!='SHA256SUMS.txt')
    atomic(stage/'SHA256SUMS.txt',sums.encode());assets=verify_checksums(stage)
    section=('PASS' if evidence['ok'] else 'BLOCKED')+' for the targeted reconstructed-distribution gates. Original failed attempts remain in the evidence history. This is an unpublished candidate, not full product acceptance. See [owner review]({prefix}distribution/RELEASE_REVIEW_9c5aeda.md) and [exact evidence]({prefix}benchmarks/distribution-9c5aeda.json). Publication still requires explicit owner authorization.'
    for path,prefix in [(root/'RELEASE_CHECKLIST.md','docs/'),(root/'docs/development/VERIFICATION.md','../')]:
        atomic(path,replace_section(path.read_text(encoding='utf-8-sig'),SECTION,section.format(prefix=prefix)).encode())
    final=dict(ok=evidence['ok'],blockers=evidence['blockers'],input_fingerprint=fingerprint,assets=assets,asset_count=len(assets),checksum_entries=len(assets)-1,
               source_commit=SOURCE,published=False,pushed=False,owner_installation_unchanged=True,
               selected_evidence={k:v['provenance'] for k,v in evidence['selected'].items()},integrity=proof)
    final['generated_document_hashes']={p:sha(root/p) for p in generated}
    json_write(record,final);json_write(state/'validation-reconciled.json',sanitized(evidence,root))
    json_write(root.parent/'ttv-distribution-9c5aeda-isolated/distribution-validation-receipt.json',
               dict(ok=evidence['ok'],original_install_receipt_sha256=proof['installed_receipt_sha256'],source_commit=SOURCE,
                    executable_sha256=EXE_SHA,gate_evidence={k:v['provenance'] for k,v in evidence['selected'].items()},
                    original_install_receipt_preserved=True,public_release_modified=False))
    return final

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument('--stage',type=Path,default=Path('G:/TTV/release-candidates/9c5aeda/release-files'))
    parser.add_argument('--owner',type=Path,default=Path('G:/TTV/app/BGGremlin-TTV.exe'))
    parser.add_argument('--inspect-only',action='store_true');args=parser.parse_args()
    try:
        result=resolve(args.root) if args.inspect_only else finalize(args.root,args.owner,args.stage)
        print(json.dumps(result,indent=2));return 0 if result['ok'] else 2
    except (EvidenceError,FileNotFoundError) as error:
        print(json.dumps(dict(ok=False,blocker=str(error),published=False)));return 2

if __name__=='__main__':raise SystemExit(main())
