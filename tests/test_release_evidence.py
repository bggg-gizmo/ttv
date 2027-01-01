"""Non-executing evidence fixtures: never claim model/process execution."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from tools.release_evidence import EvidenceError, EXE_SHA, GATES, journals_read_only, validate_native, validate_process
from tools.finalize_distribution_review import EXPECTED_NAMES, preserve, render_review, replace_section, sha, verify_checksums
from tools.finalize_distribution_review import finalize


def native_fixture():
    return dict(ok=True,frozen=True,state='complete',model='qwen35-27b-uncensored-iq3xxs',
                thinking_disabled_requested=False,cancel_reason=None,elapsed_seconds=10,
                context_tokens=2048,shards=7,model_bytes=11186387808,
                cpu_launch_flags=['--batch-size','32','--ubatch-size','32','--no-repack'],
                same_owned_process=True,owned_process_closed=True,startup_log_present=True,
                fresh_process=dict(nonempty=True,expected_word=True),hot_reused=dict(nonempty=True,expected_word=True),
                native_saved_reply=dict(nonempty=True,expected_word=True,same_owned_process=True,thinking_enabled=True,reasoning_chars=5),
                fresh_process_stream=dict(reasoning_chars=5),hot_reused_stream=dict(reasoning_chars=5),
                native_rendered_delivery=dict(answer_visible=True,reasoning_separate=True,reasoning_visible=True,selected_model='qwen35-27b-uncensored-iq3xxs'))


class EvidenceTests(unittest.TestCase):
    def published_fixture(self,home):
        root=home/'repo';state=root/'.private/release-9c5aeda';state.mkdir(parents=True)
        stage=home/'stage';stage.mkdir()
        for name in EXPECTED_NAMES:(stage/name).write_bytes(('published fixture '+name).encode())
        sums=''.join(f'{sha(p)}  {p.name}\n' for p in sorted(stage.iterdir()) if p.name!='SHA256SUMS.txt')
        (stage/'SHA256SUMS.txt').write_text(sums,encoding='utf-8',newline='\n')
        assets=verify_checksums(stage)
        (state/'review-current.json').write_text(json.dumps(dict(ok=True,assets=assets)))
        index=root/'portable/distribution/distribution.json';index.parent.mkdir(parents=True)
        from tools.release_evidence import SOURCE
        index.write_text(json.dumps(dict(binary_publication_verified=True,source_commit=SOURCE,executable_sha256=EXE_SHA,publication_report='docs/benchmarks/publication.json')))
        publication=root/'docs/benchmarks/publication.json';publication.parent.mkdir(parents=True)
        publication.write_text(json.dumps(dict(verified=True,application_source_commit=SOURCE,assets=assets)))
        (root/'RELEASE_CHECKLIST.md').write_text('Independent reconciled owner requirements\n')
        return root,stage,dict(ok=True,selected={t:{} for t in GATES},blockers=[]),publication

    def test_published_finalization_preserves_reconciled_docs_and_all_file_timestamps(self):
        with tempfile.TemporaryDirectory() as folder:
            home=Path(folder);root,stage,evidence,_=self.published_fixture(home)
            before={str(p.relative_to(home)):(p.read_bytes(),p.stat().st_mtime_ns) for p in home.rglob('*') if p.is_file()}
            with patch('tools.finalize_distribution_review.resolve',return_value=evidence),patch('tools.finalize_distribution_review.integrity',return_value={}):
                result=finalize(root,home/'owner',stage)
                second=finalize(root,home/'owner',stage)
            after={str(p.relative_to(home)):(p.read_bytes(),p.stat().st_mtime_ns) for p in home.rglob('*') if p.is_file()}
            self.assertEqual(before,after)
            self.assertTrue(result['published']);self.assertTrue(second['publication_preserved'])
            self.assertFalse(result['finalization_performed'])

    def test_published_asset_tampering_is_rejected_without_overwriting_evidence(self):
        with tempfile.TemporaryDirectory() as folder:
            home=Path(folder);root,stage,evidence,_=self.published_fixture(home)
            (stage/'Restore-TTV.ps1').write_bytes(b'tampered')
            before={str(p.relative_to(home)):p.read_bytes() for p in home.rglob('*') if p.is_file()}
            with patch('tools.finalize_distribution_review.resolve',return_value=evidence),patch('tools.finalize_distribution_review.integrity',return_value={}):
                with self.assertRaises(EvidenceError):finalize(root,home/'owner',stage)
            self.assertEqual(before,{str(p.relative_to(home)):p.read_bytes() for p in home.rglob('*') if p.is_file()})

    def test_published_state_does_not_bypass_failed_native_gate(self):
        with tempfile.TemporaryDirectory() as folder:
            home=Path(folder);root,stage,evidence,_=self.published_fixture(home)
            evidence.update(ok=False,blockers=['thinking native failed'])
            with patch('tools.finalize_distribution_review.resolve',return_value=evidence),patch('tools.finalize_distribution_review.integrity',return_value={}):
                with self.assertRaises(EvidenceError):finalize(root,home/'owner',stage)

    def test_valid_native_is_not_a_process_exit_proof(self):
        validate_native('27b-thinking',native_fixture())
        with self.assertRaises(EvidenceError):validate_process({},'a'*64,[])

    def test_missing_exit_cannot_be_converted_to_success(self):
        proof=dict(executable_sha256=EXE_SHA,receipt_sha256='a'*64,timeout_seconds=1500,
                   arguments=[],returncode=None,timed_out=False,ok=True,native_ok=True,backend_closed=True)
        with self.assertRaises(EvidenceError):validate_process(proof,'a'*64,[])

    def test_boolean_false_is_not_integer_exit_zero(self):
        proof=dict(executable_sha256=EXE_SHA,receipt_sha256='a'*64,timeout_seconds=1500,
                   arguments=[],returncode=False,timed_out=False,ok=True,native_ok=True,backend_closed=True)
        with self.assertRaises(EvidenceError):validate_process(proof,'a'*64,[])

    def test_hash_bound_external_exit_is_accepted_without_inventing_journal(self):
        proof=dict(executable_sha256=EXE_SHA,receipt_sha256='a'*64,timeout_seconds=1500,
                   arguments=['fixture'],returncode=0,timed_out=False,ok=True,native_ok=True,backend_closed=True)
        result=validate_process(proof,'a'*64,['fixture'])
        self.assertEqual(result['kind'],'external_process_capture')
        self.assertIsNone(result['operation_id'])
        with self.assertRaises(EvidenceError):validate_process(proof,'b'*64,['fixture'])

    def test_journal_requires_observed_exit_and_matching_command(self):
        argv=['fixture'];op=dict(id='fixture',state='SUCCEEDED',exit_code=0,finished='fixture',failure=None,
                                command_sha256=hashlib.sha256(json.dumps(argv).encode()).hexdigest(),artifacts=[dict(sha256='a'*64)])
        proof=dict(executable_sha256=EXE_SHA,receipt_sha256='a'*64,timeout_seconds=1500,operation=op)
        self.assertEqual(validate_process(proof,'a'*64,argv)['exit_code'],0)
        op['exit_code']=None
        with self.assertRaises(EvidenceError):validate_process(proof,'a'*64,argv)

    def test_memory_cancellation_is_never_accepted(self):
        value=native_fixture();value['cancel_reason']='sustained low available physical memory'
        with self.assertRaises(EvidenceError):validate_native('27b-thinking',value)

    def test_transient_low_minimum_is_not_a_sustained_guard_cancellation(self):
        value=native_fixture();value['minimum_available_bytes']=312930304
        validate_native('27b-thinking',value)

    def test_model_and_mode_substitution_rejected(self):
        for field,value in [('model','other'),('shards',6),('model_bytes',123),('thinking_disabled_requested',True),('cpu_launch_flags',[])]:
            fixture=native_fixture();fixture[field]=value
            with self.assertRaises(EvidenceError):validate_native('27b-thinking',fixture)

    def test_empty_journal_stays_empty(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'journal.sqlite3';path.write_bytes(b'')
            self.assertEqual(journals_read_only(folder),[])
            self.assertEqual(path.read_bytes(),b'')

    def test_section_update_is_idempotent_and_removes_contradictory_duplicates(self):
        old='# Preserved\n\n## Candidate\nFAILED\n\n## Other\nkeep\n\n## Candidate\nPENDING\n'
        current=replace_section(old,'Candidate','PASS')
        self.assertEqual(current.count('## Candidate'),1)
        self.assertNotIn('FAILED',current);self.assertIn('## Other\nkeep',current)
        self.assertEqual(replace_section(current,'Candidate','PASS'),current)

    def test_preservation_is_content_addressed_and_does_not_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            state=Path(folder);path=state/'original.json';path.write_bytes(b'original')
            preserve(state,[path]);preserve(state,[path])
            self.assertEqual(len(list((state/'history').iterdir())),1)
            self.assertEqual(path.read_bytes(),b'original')

    def test_review_lists_live_assets_and_all_checksums_verify(self):
        with tempfile.TemporaryDirectory() as folder:
            stage=Path(folder)
            for name in EXPECTED_NAMES:(stage/name).write_bytes(('fixture-'+name).encode())
            text=render_review(stage,'# fixture review')
            (stage/'RELEASE_REVIEW_9c5aeda.md').write_text(text,encoding='utf-8',newline='\n')
            sums=''.join(f'{sha(p)}  {p.name}\n' for p in sorted(stage.iterdir()) if p.name!='SHA256SUMS.txt')
            (stage/'SHA256SUMS.txt').write_text(sums,encoding='utf-8',newline='\n')
            verified=verify_checksums(stage);self.assertEqual(len(verified),11)
            for name in EXPECTED_NAMES:self.assertIn('`'+name+'`',text)
            self.assertIn('| '+str((stage/'RELEASE_REVIEW_9c5aeda.md').stat().st_size)+' |',text)
            self.assertIn(sha(stage/'Restore-TTV.ps1'),text)
            (stage/'Restore-TTV.ps1').write_bytes(b'changed')
            with self.assertRaises(EvidenceError):verify_checksums(stage)

    def test_finalization_twice_is_noop_and_preserves_original_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            home=Path(folder);root=home/'repo';state=root/'.private/release-9c5aeda';state.mkdir(parents=True)
            stage=home/'stage';stage.mkdir();install=home/'ttv-distribution-9c5aeda-isolated';install.mkdir()
            files=['portable/Bootstrap-TTV.ps1','portable/Restore-TTV.ps1','portable/distribution/model-dependencies-9c5aeda.json',
                   'docs/distribution/RELEASE_NOTES_9c5aeda.md','portable/distribution/distribution.json','portable/distribution/TTV-update-9c5aeda.json',
                   'docs/benchmarks/distribution-9c5aeda.json','docs/distribution/RELEASE_REVIEW_9c5aeda.md','docs/distribution/ISSUE_5_UPDATE_DRAFT.md',
                   'RELEASE_CHECKLIST.md','docs/development/VERIFICATION.md']
            for name in files:
                p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('{}' if p.suffix=='.json' else '# fixture\n')
            for name in EXPECTED_NAMES:(stage/name).write_text('fixture')
            (state/'validation.json').write_text('{"ok":false}')
            (state/'review-finalized.json').write_text('{"ok":false}')
            (state/'finalization-regression.json').write_text('{"ok":true,"fixture_only":true,"tests_run":1,"passed":1,"failures":0,"errors":0}')
            selected={tag:dict(receipt=native_fixture(),provenance=dict(process=dict(exit_code=0))) for tag in GATES}
            evidence=dict(ok=True,selected=selected,layout=dict(ok=True),attempts=[],blockers=[])
            proof=dict(installed_receipt_sha256='a'*64)
            with patch('tools.finalize_distribution_review.resolve',return_value=evidence),patch('tools.finalize_distribution_review.integrity',return_value=proof):
                first=finalize(root,home/'owner.exe',stage)
                before={p.name:(p.read_bytes(),p.stat().st_mtime_ns) for p in stage.iterdir()}
                second=finalize(root,home/'owner.exe',stage)
                after_second={p.name:(p.read_bytes(),p.stat().st_mtime_ns) for p in stage.iterdir()}
                checklist=root/'RELEASE_CHECKLIST.md'
                checklist.write_text(checklist.read_text()+'\n## Prepared 9c5aeda public distribution review\n\nSTALE FAILURE\n')
                repaired=finalize(root,home/'owner.exe',stage)
            self.assertTrue(first['ok']);self.assertTrue(second['idempotent'])
            self.assertTrue(repaired['ok']);self.assertNotIn('STALE FAILURE',(root/'RELEASE_CHECKLIST.md').read_text())
            self.assertEqual(before,after_second)
            self.assertEqual({n:v[0] for n,v in before.items()},{p.name:p.read_bytes() for p in stage.iterdir()})
            self.assertEqual((state/'validation.json').read_text(),'{"ok":false}')
            self.assertEqual((state/'review-finalized.json').read_text(),'{"ok":false}')
            self.assertEqual((root/'RELEASE_CHECKLIST.md').read_text().count('## Prepared 9c5aeda public distribution review'),1)

    def test_blocked_review_retains_failed_exit_and_never_claims_gate_passed(self):
        with tempfile.TemporaryDirectory() as folder:
            home=Path(folder);root=home/'repo';state=root/'.private/release-9c5aeda';state.mkdir(parents=True)
            stage=home/'stage';stage.mkdir();(home/'ttv-distribution-9c5aeda-isolated').mkdir()
            for name in ['portable/Bootstrap-TTV.ps1','portable/Restore-TTV.ps1',
                         'portable/distribution/model-dependencies-9c5aeda.json','docs/distribution/RELEASE_NOTES_9c5aeda.md',
                         'portable/distribution/distribution.json','portable/distribution/TTV-update-9c5aeda.json',
                         'RELEASE_CHECKLIST.md','docs/development/VERIFICATION.md']:
                p=root/name;p.parent.mkdir(parents=True,exist_ok=True)
                p.write_text('{}' if p.suffix=='.json' else '# fixture\n')
            (root/'docs/benchmarks').mkdir()
            for name in EXPECTED_NAMES:(stage/name).write_text('fixture')
            (state/'validation.json').write_text('{"ok":false}')
            (state/'review-finalized.json').write_text('{"ok":false}')
            (state/'finalization-regression.json').write_text('{"ok":true,"tests_run":1,"passed":1,"failures":0,"errors":0}')
            failed=dict(gate='27b-thinking',native_passed=False,process_status='OBSERVED_NONZERO_EXIT',
                        observed_execution=dict(exit_code=1),cancel_reason='sustained low available physical memory')
            selected={tag:dict(receipt=native_fixture(),provenance=dict(process=dict(exit_code=0))) for tag in GATES if tag!='27b-thinking'}
            evidence=dict(ok=False,selected=selected,layout=dict(ok=True),attempts=[failed],blockers=['thinking gate failed'])
            with patch('tools.finalize_distribution_review.resolve',return_value=evidence),patch('tools.finalize_distribution_review.integrity',return_value=dict(installed_receipt_sha256='a'*64)):
                result=finalize(root,home/'owner.exe',stage)
                before={p.name:(p.read_bytes(),p.stat().st_mtime_ns) for p in stage.iterdir()}
                second=finalize(root,home/'owner.exe',stage)
            self.assertFalse(result['ok']);self.assertFalse(second['ok']);self.assertTrue(second['idempotent'])
            self.assertEqual(before,{p.name:(p.read_bytes(),p.stat().st_mtime_ns) for p in stage.iterdir()})
            report=json.loads((stage/'distribution-9c5aeda.json').read_text())
            self.assertFalse(report['ok']);self.assertEqual(set(report['gates']),set(GATES))
            self.assertEqual(report['gates']['27b-thinking']['latest_attempt']['observed_execution']['exit_code'],1)
            self.assertFalse(json.loads((stage/'distribution.json').read_text())['packaged_verification_passed'])
            self.assertIn('BLOCKED',(stage/'RELEASE_REVIEW_9c5aeda.md').read_text())
            self.assertNotIn('All six required native-plus-process gates passed.',(stage/'RELEASE_REVIEW_9c5aeda.md').read_text())
            self.assertEqual((state/'validation.json').read_text(),'{"ok":false}')
            self.assertEqual((state/'review-finalized.json').read_text(),'{"ok":false}')
