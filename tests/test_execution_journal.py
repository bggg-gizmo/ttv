import hashlib
import json
from pathlib import Path
import sys
import subprocess
import tempfile
import unittest
from ttv.core.execution_journal import ExecutionJournal


class ExecutionJournalTests(unittest.TestCase):
    def test_failures_and_artifacts_survive_reopen(self):
        with tempfile.TemporaryDirectory() as folder:
            journal=ExecutionJournal(folder)
            failed=journal.run('M76','failure test',[sys.executable,'-c','raise SystemExit(7)'])
            self.assertEqual(failed['exit_code'],7)
            target=Path(folder)/'result.txt'
            result=journal.run('M76','artifact test',[sys.executable,'-c',
                'from pathlib import Path; Path("result.txt").write_text("actual output")'],
                cwd=folder,artifacts=[target])
            self.assertEqual(result['artifacts'][0]['sha256'],hashlib.sha256(b'actual output').hexdigest())
            self.assertEqual(len(ExecutionJournal(folder).records()),2)
            self.assertEqual(json.loads((Path(folder)/'checkpoint.json').read_text())['incomplete'],[])

    def test_unfinished_operation_remains_inspectable_without_model_session(self):
        with tempfile.TemporaryDirectory() as folder:
            record=ExecutionJournal(folder).start('M76','interrupted monitor',['command','secret-token'])
            reopened=ExecutionJournal(folder)
            reopened.snapshot(Path(folder)/'recovery.json')
            snapshot=(Path(folder)/'recovery.json').read_text()
            self.assertIn(record['id'],json.loads(snapshot)['incomplete'])
            self.assertNotIn('secret-token',snapshot)

    def test_timeout_and_missing_artifact_are_failures(self):
        with tempfile.TemporaryDirectory() as folder:
            journal=ExecutionJournal(folder)
            record=journal.run('M76','timeout',[sys.executable,'-c','import time; time.sleep(30)'],timeout=.1)
            self.assertEqual(record['failure'],'Command timeout')
            result=journal.run('M76','missing output',[sys.executable,'-c','pass'],artifacts=[Path(folder)/'absent'])
            self.assertEqual(result['state'],'FAILED')

    def test_abrupt_monitor_exit_preserves_committed_start(self):
        with tempfile.TemporaryDirectory() as folder:
            code=('import os,sys; from ttv.core.execution_journal import ExecutionJournal; '
                  'ExecutionJournal(sys.argv[1]).start("M76","abrupt monitor",["command"]); '
                  'os._exit(9)')
            result=subprocess.run([sys.executable,'-c',code,folder],cwd=Path(__file__).resolve().parent.parent)
            self.assertEqual(result.returncode,9)
            rows=ExecutionJournal(folder).records()
            self.assertEqual(len(rows),1)
            self.assertEqual(rows[0]['state'],'RUNNING')
