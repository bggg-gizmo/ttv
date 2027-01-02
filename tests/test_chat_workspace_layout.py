import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from PySide6.QtWidgets import QApplication,QWidget
from ttv.chat.persona_chat import PersonaLibrary
from ttv.ui.native_studios import ChatPane


class ChatWorkspaceLayoutTests(unittest.TestCase):
    def test_history_and_reasoning_share_resizable_viewport_and_scale_persists(self):
        app=QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            owner=QWidget();owner.local_studio=SimpleNamespace(root=Path(folder),library=PersonaLibrary(Path(folder)/'personas'),catalogue=lambda:{'models':[]})
            preferences={'show_model_reasoning':True}
            with patch('ttv.voice.ttv_core.read_settings',side_effect=lambda:dict(preferences)),patch('ttv.voice.ttv_core.save_settings',side_effect=preferences.update):
                pane=ChatPane(owner);pane.resize(800,620);pane.show();app.processEvents()
                self.assertTrue(pane.answer_panel.isAncestorOf(pane.history))
                self.assertFalse(pane.options_scroll.isAncestorOf(pane.history))
                self.assertTrue(pane.options_scroll.isHidden())
                self.assertTrue(pane.log.isHidden())
                self.assertFalse(pane.history.isHidden())
                pane.show_model_reasoning('Example provider reasoning');app.processEvents()
                with patch('ttv.voice.ttv_core.read_settings',side_effect=AssertionError('Polling must not read USB settings')):
                    pane.show_model_reasoning('New provider reasoning')
                    pane.show_model_reasoning('New provider reasoning')
                self.assertFalse(pane.reasoning_panel.isHidden())
                pane.reasoning_details.setChecked(False);self.assertTrue(pane.reasoning_panel.isHidden())
                pane.show_model_reasoning('Expanded real provider field fixture')
                self.assertTrue(pane.reasoning_panel.isHidden())
                pane.reasoning_details.setChecked(True);self.assertFalse(pane.reasoning_panel.isHidden())
                self.assertEqual(pane.reasoning_view.toPlainText(),'Expanded real provider field fixture')
                pane.details_toggle.setChecked(True);self.assertFalse(pane.log.isHidden())
                pane.details_toggle.setChecked(False);self.assertTrue(pane.log.isHidden())
                self.assertEqual(pane.chat_splitter.count(),2)
                pane.reset_chat_split();app.processEvents()
                sizes=pane.chat_splitter.sizes();self.assertLess(abs(sizes[0]-sizes[1]),max(50,sum(sizes)//4))
                pane.ui_scale.setValue(110);self.assertEqual(preferences['gguf_chat_ui_scale'],110)
                pane.reasoning_toggle.setChecked(False);self.assertTrue(pane.reasoning_panel.isHidden());self.assertFalse(preferences['show_model_reasoning'])
                pane.thinking_toggle.setChecked(False);self.assertFalse(pane.card['thinking_enabled'])
                pane.timer.stop();pane.draft_timer.stop();pane.close();owner.close()
