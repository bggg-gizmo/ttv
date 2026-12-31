import json,os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from ttv.core.execution_journal import ExecutionJournal
from ttv.image.image_edit_operations import protected_composite,export_prompt,source_dimensions


class EditOperations(unittest.TestCase):
    def test_empty_native_edit_mask_stops_before_any_model_process(self):
        from ttv.image.instruction_edit_backend import generate,model_dir,IDS
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);source=root/'source.png';mask=root/'empty.png'
            Image.new('RGB',(64,64),'red').save(source);Image.new('L',(64,64)).save(mask)
            with patch('ttv.image.instruction_edit_backend.installed',return_value=True),patch('ttv.core.optional_engines._run') as run:
                with self.assertRaisesRegex(ValueError,'Paint white'):
                    generate(source,root/'out.png','Fix hat','',4,1,42,64,64,1,lambda *_:None,lambda:False,
                             model_dir_path=model_dir(IDS[0]),mask=mask)
                run.assert_not_called()
    def test_only_selected_pixels_change_and_source_is_untouched(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);source=root/'source.png';proposal=root/'proposal.png';mask=root/'mask.png'
            Image.new('RGB',(64,64),'red').save(source);Image.new('RGB',(64,64),'blue').save(proposal)
            selected=Image.new('L',(64,64));selected.paste(255,(0,0,16,16));selected.save(mask)
            result,_=protected_composite(source,proposal,mask)
            self.assertEqual(result.getpixel((2,2)),(0,0,255));self.assertEqual(result.getpixel((40,40)),(255,0,0))
            with Image.open(source) as original:self.assertEqual(original.getpixel((2,2)),(255,0,0))

    def test_prompt_export_is_explicit_and_keeps_literal_user_text(self):
        with tempfile.TemporaryDirectory() as folder:
            target=Path(folder)/'prompt.json'
            export_prompt(target,'Change only the hat.','',dict(model='mage-flow-edit-turbo-q6'))
            data=json.loads(target.read_text(encoding='utf-8'))
            self.assertEqual(data['prompt'],'Change only the hat.')
            self.assertEqual(list(Path(folder).iterdir()),[target])

    def test_source_aspect_stays_portrait_within_cpu_limits(self):
        with tempfile.TemporaryDirectory() as folder:
            source=Path(folder)/'portrait.png';Image.new('RGB',(512,768)).save(source)
            self.assertEqual(source_dimensions(source),(512,768))

    def test_queued_command_is_durable_and_cannot_be_claimed_twice(self):
        with tempfile.TemporaryDirectory() as folder:
            journal=ExecutionJournal(folder);argv=[sys.executable,'-c','pass']
            queued=journal.enqueue('M24','durable test',argv)
            self.assertEqual(ExecutionJournal(folder).records()[0]['state'],'QUEUED')
            self.assertIn(queued['id'],json.loads((Path(folder)/'checkpoint.json').read_text())['incomplete'])
            with self.assertRaises(ValueError):journal.run('M24','durable test',[sys.executable,'-c','raise SystemExit(1)'],queued_id=queued['id'])
            result=journal.run('M24','durable test',argv,queued_id=queued['id'])
            self.assertEqual(result['id'],queued['id']);self.assertEqual(result['state'],'SUCCEEDED')
            with self.assertRaises(ValueError):journal.run('M24','durable test',argv,queued_id=queued['id'])


class HumanEditingWorkflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.app=QApplication.instance() or QApplication([])
    def test_ghost_guidance_fades_without_entering_user_input(self):
        from ttv.image.image_edit_widgets import ProgressivePrompt
        widget=ProgressivePrompt();widget.set_example('Put the person on a beach.')
        self.assertEqual(widget.toPlainText(),'');self.assertEqual(widget.ghost_fraction(),1.)
        widget.setPlainText('A');self.assertGreater(widget.ghost_fraction(),0);self.assertLess(widget.ghost_fraction(),1)
        self.assertEqual(widget.toPlainText(),'A')
        widget.resize(500,150);widget.show();self.app.processEvents();widget.grab();widget.close();widget.deleteLater()
    def test_native_recipe_mask_and_manual_json_work_without_changing_metadata_default(self):
        from PySide6.QtWidgets import QWidget,QFileDialog
        from PySide6.QtCore import QCoreApplication,QEvent
        from ttv.image.image_panel import ImageStudio
        with tempfile.TemporaryDirectory() as folder,patch.dict(os.environ,{'APPDATA':folder,'LOCALAPPDATA':folder,'TTV_ENGINE_ROOT':str(Path(folder)/'engines')}):
            owner=QWidget();panel=ImageStudio(owner,workflow_id='image-edit',default_mode='edit')
            try:
                index=panel.pipeline_pick.findData('mage-flow-edit-turbo-q6');self.assertGreaterEqual(index,0)
                panel.pipeline_pick.setCurrentIndex(index)
                self.assertIn('Instruction',panel.model_role.text());self.assertIn('Not installed',panel.model_role.text())
                panel.edit_intent.setCurrentIndex(panel.edit_intent.findData('region'))
                self.assertEqual(panel.mode.currentData(),'masked');self.assertTrue(panel.mask_button.isEnabled())
                panel.edit_intent.setCurrentIndex(panel.edit_intent.findData('fullbody'))
                self.assertEqual(panel.dimensions(),(768,1024));self.assertEqual(panel.mode.currentData(),'edit')
                self.assertFalse(panel.preserve_subject.isChecked())
                panel.prompt.setPlainText('Pull the camera back.');output=Path(folder)/'manual.json'
                with patch.object(QFileDialog,'getSaveFileName',return_value=(str(output),'JSON')):panel.save_prompt_json()
                self.assertEqual(json.loads(output.read_text(encoding='utf-8'))['prompt'],'Pull the camera back.')
                self.assertFalse(panel.save_metadata.isChecked())
            finally:
                panel.draft_timer.stop();owner.close();owner.deleteLater()
                QCoreApplication.sendPostedEvents(None,QEvent.Type.DeferredDelete);self.app.processEvents()
