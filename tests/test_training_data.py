import json,tempfile,unittest
from pathlib import Path
from training_data import DatasetStore,read_examples,normalize
from training_worker import load_base


class DatasetTests(unittest.TestCase):
    def test_real_document_import_is_reusable_and_detects_changes(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);source=root/'procedure.md';source.write_text('An actual project procedure. '*400)
            store=DatasetStore(root/'datasets');card=store.import_file(source)
            target=store.path(card['id']);rows=read_examples(target)
            self.assertEqual(''.join(r['text'] for r in rows),source.read_text())
            target.write_text('{"text":"changed"}\n')
            with self.assertRaises(ValueError):store.path(card['id'])
    def test_chat_and_prompt_completion_are_validated(self):
        self.assertEqual(normalize({'prompt':'Input','completion':'Output'})['messages'][-1],{'role':'assistant','content':'Output'})
        for value in [{'messages':[{'role':'user','content':'No target'}]},{'text':''},{'messages':[{'role':'bad','content':'x'}]}]:
            with self.assertRaises(ValueError):normalize(value)
    def test_gguf_is_not_presented_as_trainable_transformers_weights(self):
        with tempfile.TemporaryDirectory() as folder:
            base=Path(folder)/'model.gguf';base.write_bytes(b'GGUF')
            with self.assertRaisesRegex(ValueError,'GGUF'):load_base({'base':str(base)})
