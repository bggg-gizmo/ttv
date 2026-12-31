import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from ttv.chat.local_knowledge import KnowledgeStore
from ttv.chat.persona_chat import PersonaLibrary
from ttv.agents.local_agents import AgentLibrary,WorkspaceBroker


class KnowledgeTests(unittest.TestCase):
    def test_import_edit_disable_and_bounded_retrieval_survive_reopen(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);source=root/'rust.md';source.write_text('Rust ownership procedure: preserve lifetimes. '+'example '*1000)
            store=KnowledgeStore(root/'knowledge');entry=store.import_file(source,'skill')
            text,selected=KnowledgeStore(store.root).context('Use skill: rust',budget=700)
            self.assertIn('Rust ownership',text);self.assertTrue(selected[0]['excerpt']);self.assertLessEqual(len(text),700)
            store.save(dict(entry,enabled=False));self.assertEqual(store.context('rust')[1],[])
            store.save(dict(entry,content='Rust lifetime procedure updated.'))
            self.assertIn('updated',store.context('rust')[0])

    def test_saved_skill_reaches_both_chat_and_agent_without_granting_tools(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);KnowledgeStore(root/'knowledge').save(dict(name='GDScript',kind='skill',content='Use typed GDScript signals.'))
            chat=PersonaLibrary(root/'personas');card=chat.save(dict(name='Test',mode='chat',messages=[]))
            with patch('ttv.chat.persona_chat.complete',return_value='A reply') as model,patch('ttv.models.studio_models.catalogue',return_value=[]):
                chat.chat(card['id'],'Use GDScript','selected',lambda *_:None,lambda:False)
            self.assertIn('typed GDScript signals',model.call_args.args[0][0]['content'])
            work=root/'work';work.mkdir();agents=AgentLibrary(root/'agents');agent=agents.save(dict(model='selected',mode='task'))
            broker=WorkspaceBroker(work,['read'])
            with patch('ttv.chat.persona_chat.complete',return_value='{"answer":"Read only"}') as model:
                agents.run(agent,'Use GDScript',broker,lambda *_:None,lambda:False)
            self.assertIn('typed GDScript signals',model.call_args.args[0][0]['content']);self.assertNotIn('execute',broker.capabilities)

    def test_native_manager_saves_reusable_entry(self):
        from PySide6.QtWidgets import QApplication
        from ttv.chat.knowledge_dialog import KnowledgeDialog
        app=QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            dialog=KnowledgeDialog(folder);dialog.name.setText('My procedure');dialog.kind.setCurrentText('skill')
            dialog.content.setPlainText('Follow the saved user procedure.');self.assertTrue(dialog.save())
            self.assertEqual(KnowledgeStore(folder).list()[0]['name'],'My procedure');dialog.close()
