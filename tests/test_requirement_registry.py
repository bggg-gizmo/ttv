import json
from pathlib import Path
import unittest
import tempfile
from unittest.mock import patch


class RequirementRegistryTests(unittest.TestCase):
    def test_sync_preserves_additive_owner_requests(self):
        from tools import sync_requirements
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'requirements.json'
            path.write_text(json.dumps({'requirements':[{'id':'UX-SIDEBAR-001','description':'owner requirement'}]}))
            with patch.object(sync_requirements,'DESTINATION',path),patch.object(sync_requirements,'collect',return_value=[]):
                sync_requirements.sync()
            self.assertEqual(json.loads(path.read_text())['requirements'][0]['id'],'UX-SIDEBAR-001')
    def test_all_master_sections_and_original_duplicate_19_are_preserved(self):
        path=Path(__file__).resolve().parent.parent/'docs/requirements/requirements.json'
        records=json.loads(path.read_text(encoding='utf-8'))['requirements']
        identifiers=[item['id'] for item in records]
        self.assertEqual(len(identifiers),len(set(identifiers)))
        for number in range(1,92):
            self.assertTrue(any(identifier.startswith(f'M{number:02d}.') for identifier in identifiers))
        self.assertTrue({'19A','19B'}.issubset({item['original_item'] for item in records}))
        for item in records:
            for key in ('dependencies','implementation_status','verification_status','source_files','tests',
                        'evidence','limitations','blockers','next_action','release_implications'):
                self.assertIn(key,item)
