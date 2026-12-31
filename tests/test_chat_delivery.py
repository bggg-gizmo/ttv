import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ttv.chat.code_artifacts import extract,save_files,save_document
from ttv.chat.persona_chat import PersonaLibrary


class ChatDeliveryTests(unittest.TestCase):
    def test_continuation_appends_missing_code_without_replaying_existing_response(self):
        with tempfile.TemporaryDirectory() as folder:
            library=PersonaLibrary(folder)
            original='```python\ndef main():\n    print("hello")\n'
            card=library.save(dict(name='Code',mode='chat',messages=[dict(role='assistant',content=original)]))
            with patch('ttv.chat.persona_chat.complete',return_value={'text':original+'main()\n```'}),patch('ttv.models.studio_models.catalogue',return_value=[]):
                card=library.chat(card['id'],'Continue','chosen',lambda *_:None,lambda:False,continuation=True)
            self.assertEqual(len(card['messages']),1)
            self.assertEqual(card['messages'][0]['content'],original+'main()\n```')
            self.assertEqual(extract(card['messages'][0]['content'])['main.py'],'def main():\n    print("hello")\nmain()\n')

    def test_cancelled_continuation_preserves_original_and_new_partial(self):
        with tempfile.TemporaryDirectory() as folder:
            library=PersonaLibrary(folder)
            card=library.save(dict(name='Code',mode='chat',messages=[dict(role='assistant',content='Existing answer. ')]))
            def interrupted(*args,**kwargs):
                kwargs['on_chunk']('New partial.');raise InterruptedError('stop')
            with patch('ttv.chat.persona_chat.complete',side_effect=interrupted),patch('ttv.models.studio_models.catalogue',return_value=[]):
                with self.assertRaises(InterruptedError):library.chat(card['id'],'Continue','chosen',lambda *_:None,lambda:False,continuation=True)
            saved=library.get(card['id'])['messages'][-1]
            self.assertEqual(saved['content'],'Existing answer. New partial.');self.assertTrue(saved['partial'])

    def test_rust_and_gdscript_have_real_extensions_and_text_partners(self):
        with tempfile.TemporaryDirectory() as folder:
            files=extract('```rust\nfn main() {}\n```\n```gdscript\nextends Node\n```')
            save_files(folder,files)
            self.assertEqual((Path(folder)/'main.rs').read_text(),(Path(folder)/'main.rs.txt').read_text())
            self.assertEqual((Path(folder)/'main.gd').read_text(),'extends Node\n')
            with self.assertRaises(FileExistsError):save_files(folder,files)

    def test_pdf_is_valid_binary_with_readable_text_partner(self):
        from PySide6.QtWidgets import QApplication
        app=QApplication.instance() or QApplication([])
        from pypdf import PdfReader
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'reply.pdf';save_document(path,'A genuine exported document.\nSecond line.')
            self.assertTrue(path.read_bytes().startswith(b'%PDF-'))
            text=''.join(p.extract_text() or '' for p in PdfReader(path).pages)
            self.assertIn('genuine',text);self.assertIn('Second',text)
            self.assertIn('Second line.',path.with_name('reply.pdf.txt').read_text())

    def test_ready_attachment_content_is_submitted_and_failed_processing_is_blocked(self):
        from ttv.ui.native_studios import ChatPane
        from PySide6.QtWidgets import QApplication,QLabel,QPlainTextEdit,QTextBrowser
        from PySide6.QtCore import QTimer
        from types import SimpleNamespace
        app=QApplication.instance() or QApplication([])
        pane=SimpleNamespace(attachment=Path('sample.json'),attachment_status=QLabel(),attachment_loading=True,attachment_text=None,persist_draft=lambda **_:None)
        ChatPane.attachment_ready(pane,{'content':'[Selected file]\n{"answer":42}'})
        self.assertIn('Ready for selected model',pane.attachment_status.text())
        self.assertIn('42',pane.attachment_text)
        requests=[];errors=[]
        pane.active=False;pane.models=SimpleNamespace(currentData=lambda:'chosen');pane.card={'id':'a'*32,'name':'Test'}
        pane.message=QPlainTextEdit('Read this file');pane.save=lambda:None;pane.show_card=lambda:None
        pane.watch=lambda request,callback:requests.append(request);pane.chat_done=lambda *_:None;pane.error=errors.append
        pane.role=SimpleNamespace(currentIndex=lambda:0);pane.stream_reply=QTextBrowser();pane.typing_label=QLabel();pane.typing_timer=QTimer()
        ChatPane.send(pane)
        self.assertIn('42',requests[-1]['text']);self.assertEqual(requests[-1]['model'],'chosen')
        pane.attachment=Path('sample.json')
        ChatPane.attachment_ready(pane,{'error':'Unreadable PDF'})
        self.assertIsNone(pane.attachment_text);self.assertIn('Unreadable PDF',pane.attachment_status.text())
        ChatPane.send(pane);self.assertEqual(len(requests),1);self.assertIn('not ready',errors[-1])
