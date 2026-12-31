"""Verify new editor dispatch, component identity and native control wiring."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image
from ttv.image.instruction_edit_backend import command, identify, manifest, model_dir, IDS


class InstructionEditors(unittest.TestCase):
    def test_resource_report_measures_a_real_child_process(self):
        import sys
        from ttv.core.optional_engines import _run
        messages=[]
        # Windows venv python.exe is a redirector. Measure a real executable,
        # like sd-cli.exe, and touch allocated pages so residency is observable.
        _run([sys._base_executable,'-c',"import time; a=bytearray(b'x'*(32*1024*1024)); time.sleep(1.1)"],
             lambda _,message:messages.append(message),lambda:False,resource_report=True)
        data=json.loads(next(m.removeprefix('TTV_RESOURCE ') for m in messages if m.startswith('TTV_RESOURCE ')))
        if os.name=='nt':
            self.assertTrue(data['available']);self.assertGreater(data['peak_working_set_bytes'],32*1024*1024)
        self.assertGreater(data['seconds'],1)

    def test_reference_and_exact_architecture_components_are_passed(self):
        for identifier in IDS:
            cfg=1 if identifier==IDS[0] else 4.5
            cmd=command(identifier,Path('reference.png'),Path('new.png'),'beach','',4,cfg,12,512,768,2)
            self.assertEqual(cmd[cmd.index('-r')+1],'reference.png')
            self.assertEqual(cmd[cmd.index('--backend')+1],'cpu')
            self.assertIn(str(model_dir(identifier)),cmd[cmd.index('--diffusion-model')+1])
            self.assertEqual(identify(model_dir(identifier)),identifier)
            if identifier!=IDS[2]:
                self.assertIn('--llm_vision',cmd)
                self.assertIn('--llm',cmd)
            else:
                self.assertIn('--t5xxl',cmd);self.assertIn('--clip_l',cmd)
                self.assertEqual(cmd[cmd.index('--cfg-scale')+1],'1')
                self.assertEqual(cmd[cmd.index('--guidance')+1],'4.5')

    def test_selected_editor_cannot_fall_through_to_diffusers(self):
        from ttv.image.image_engine import generate_image
        with tempfile.TemporaryDirectory() as folder:
            source=Path(folder)/'reference.png';Image.new('RGB',(512,768),'blue').save(source)
            with patch('ttv.image.instruction_edit_backend.generate') as generate,patch('ttv.image.image_engine._worker') as worker:
                generate_image(source,Path(folder)/'out.png','move to beach','',.35,4,1,4,512,
                               lambda *_:None,lambda:False,model_dir=model_dir(IDS[0]),width=512,height=768)
                worker.assert_not_called();generate.assert_called_once()
                args=generate.call_args.args
                self.assertIn('Preserve the reference subject identity',args[2])
                self.assertEqual(generate.call_args.kwargs['model_dir_path'],model_dir(IDS[0]))

    def test_missing_editor_assets_are_not_advertised_as_installed(self):
        from ttv.image.instruction_edit_backend import installed
        with tempfile.TemporaryDirectory() as folder,patch.dict(os.environ,{'TTV_ENGINE_ROOT':folder}):
            self.assertTrue(all(not installed(identifier) for identifier in IDS))

    def test_bundled_notices_are_verified_and_existing_notices_preserved(self):
        from ttv.image.instruction_edit_backend import retain_notices
        fixture=dict(models={'editor':dict(components=[],license='MIT')},components={},sources=[])
        with tempfile.TemporaryDirectory() as folder,patch('ttv.image.instruction_edit_backend.manifest',return_value=fixture):
            receipt=retain_notices('editor',asset_root=folder)
            records=json.loads(receipt.read_text(encoding='utf-8'))['notices']
            self.assertEqual(len(records),2)
            existing=Path(folder)/records[0]['file'];existing.write_text('owner notice',encoding='utf-8')
            with self.assertRaisesRegex(RuntimeError,'preserved'):retain_notices('editor',asset_root=folder)
            self.assertEqual(existing.read_text(encoding='utf-8'),'owner notice')

    def test_new_family_capabilities_reject_unsupported_sd_options(self):
        from ttv.image.image_capabilities import describe
        for identifier in IDS:
            cap=describe(identifier,model_dir(identifier))
            self.assertTrue(cap['edit']);self.assertFalse(cap['text'])
            self.assertTrue(cap['mask']);self.assertFalse(cap['outpaint']);self.assertFalse(cap['lora'])
            self.assertFalse(cap['strength']);self.assertFalse(cap['scheduler'])
        with self.assertRaisesRegex(ValueError,'4 steps'):
            command(IDS[0],'in.png','out.png','beach','',20,1,1,512,512)


class NativeInstructionControls(unittest.TestCase):
    def test_model_choice_selects_editor_and_controls_without_any_server(self):
        from PySide6.QtWidgets import QApplication,QWidget
        from PySide6.QtCore import QCoreApplication,QEvent
        from ttv.image.image_panel import ImageStudio
        app=QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder,patch.dict(os.environ,{'APPDATA':folder,'LOCALAPPDATA':folder,'TTV_ENGINE_ROOT':str(Path(folder)/'engines')}):
            owner=QWidget();panel=ImageStudio(owner,workflow_id='edit',default_mode='edit')
            try:
                for identifier in IDS:
                    panel.pipeline_pick.addItem(manifest()['models'][identifier]['name'],identifier)
                    panel.pipeline_pick.setCurrentIndex(panel.pipeline_pick.findData(identifier))
                    self.assertEqual(panel.model_dir.text(),str(model_dir(identifier)))
                    self.assertEqual(panel.mode.currentData(),'edit')
                    self.assertFalse(panel.strength.isEnabled())
                    self.assertFalse(panel.preview_interval.isEnabled())
                    self.assertTrue(panel.preserve_subject.isChecked())
                    self.assertFalse(panel.preserve_subject.isHidden())
                    self.assertEqual(panel.steps.value(),4 if identifier==IDS[0] else (40 if identifier==IDS[1] else 20))
                    with patch.object(panel,'start_job') as start:
                        panel.install_model()
                        job=start.call_args.args[0]
                        self.assertEqual(job.mode,'install-model');self.assertEqual(job.settings['id'],identifier)
                        job.deleteLater()
                self.assertEqual(panel.guidance.value(),2.5)
                panel.steps.setValue(17);panel.guidance.setValue(3.2)
                installed_models=[dict(id=i,name=manifest()['models'][i]['name'],kind='image',installed=True) for i in IDS]
                with patch('ttv.models.studio_models.catalogue',return_value=installed_models):panel.refresh_models()
                self.assertEqual(panel.pipeline_pick.currentData(),IDS[2])
                self.assertEqual(panel.steps.value(),17);self.assertEqual(panel.guidance.value(),3.2)
                panel.preserve_subject.setChecked(False);panel.save_draft()
                from ttv.voice.ttv_core import read_settings
                self.assertFalse(read_settings()['image_workflows']['edit']['preserve_subject'])
            finally:
                panel.draft_timer.stop();owner.close();owner.deleteLater()
                QCoreApplication.sendPostedEvents(None,QEvent.Type.DeferredDelete);app.processEvents()
