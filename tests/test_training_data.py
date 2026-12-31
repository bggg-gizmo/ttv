import json,tempfile,unittest
from pathlib import Path
from ttv.training.training_data import DatasetStore,read_examples,normalize
from ttv.training.training_worker import load_base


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
class DatasetVersionTests(__import__('unittest').TestCase):
    def test_native_editor_versions_preserve_original_and_validate_targets(self):
        import tempfile,json
        from pathlib import Path
        from ttv.training.training_data import DatasetStore
        with tempfile.TemporaryDirectory() as directory:
            store=DatasetStore(Path(directory));first=store.create([{'prompt':'Question','completion':'Original answer'}],'Original')
            original=store.path(first['id']).read_bytes()
            edited=store.create([{'prompt':'Question','completion':'Edited answer'}],'Edited',first['id'])
            self.assertEqual(store.path(first['id']).read_bytes(),original)
            self.assertEqual(edited['parent_dataset'],first['id']);self.assertNotEqual(first['sha256'],edited['sha256'])
            with self.assertRaises(ValueError):store.create([{'messages':[{'role':'user','content':'No target'}]}],'Invalid')
