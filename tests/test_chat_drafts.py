import tempfile
import unittest
from pathlib import Path
from ttv.chat.persona_chat import PersonaLibrary


class DraftTests(unittest.TestCase):
    def test_drafts_are_isolated_and_cached_attachment_survives_source_removal(self):
        with tempfile.TemporaryDirectory() as folder:
            library=PersonaLibrary(folder);a=library.save({'name':'A'});b=library.save({'name':'B'})
            library.save_draft(a['id'],'Unsent request',Path(folder)/'no-longer-present.json','Extracted content')
            reopened=PersonaLibrary(folder)
            self.assertEqual(reopened.get_draft(a['id'])['attachment_text'],'Extracted content')
            self.assertEqual(reopened.get_draft(b['id']),{})
            reopened.clear_draft(a['id']);self.assertEqual(reopened.get_draft(a['id']),{})
    def test_native_chat_switch_restores_draft_and_blocks_switch_during_work(self):
        from PySide6.QtWidgets import QApplication,QWidget
        from types import SimpleNamespace
        from ttv.ui.native_studios import ChatPane
        app=QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            owner=QWidget();owner.local_studio=SimpleNamespace(root=Path(folder),library=PersonaLibrary(Path(folder)/'personas'),catalogue=lambda:{'models':[]})
            pane=ChatPane(owner);first=pane.card['id'];pane.message.setPlainText('Draft A');pane.new()
            pane.message.setPlainText('Draft B');pane.saved.setCurrentIndex(pane.saved.findData(first))
            self.assertEqual(pane.message.toPlainText(),'Draft A')
            pane.job_id='active';pane.new();self.assertEqual(pane.card['id'],first);pane.job_id=None
            pane.timer.stop();pane.draft_timer.stop();pane.close();owner.close()
