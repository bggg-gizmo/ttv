import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from ttv.core.host_output import saved_host_output
from ttv.core.output_paths import default_target,output_root
from ttv.core import portable_state


class HostOutputTests(unittest.TestCase):
    def test_saved_windows_choice_is_discovered_without_mutating_portable_profile(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);host=root/'host';config=host/'BGGremlinGroup/TTV/settings.json';config.parent.mkdir(parents=True)
            config.write_text(json.dumps(dict(output_root=str(root/'host-output'))))
            portable=root/'portable';portable.mkdir()
            with patch.dict(os.environ,dict(TTV_HOST_APPDATA=str(host),APPDATA=str(portable))):
                self.assertEqual(saved_host_output(),root/'host-output')
                self.assertFalse((portable/'BGGremlinGroup/TTV/settings.json').exists())

    def test_frozen_portable_configuration_preserves_original_host_profile_reference(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);app=root/'app';(app/'engines').mkdir(parents=True);original=str(root/'host')
            with patch.object(tempfile,'tempdir',tempfile.tempdir),patch.dict(os.environ,dict(APPDATA=original,TTV_DATA_ROOT=str(root/'usb-profile')),clear=True),patch.object(portable_state.sys,'frozen',True,create=True),patch.object(portable_state.sys,'executable',str(app/'test.exe')):
                portable_state.configure();portable_state.configure()
                self.assertEqual(os.environ['TTV_HOST_APPDATA'],original)
                self.assertNotEqual(os.environ['APPDATA'],original)

    def test_explicit_host_choice_persists_and_writes_actual_artifact(self):
        from ttv.voice.ttv_core import save_settings,read_settings
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);selected=root/'selected-host'/'TTV Outputs'
            with patch.dict(os.environ,dict(APPDATA=str(root/'settings'),TTV_OUTPUT_ROOT=str(root/'portable-default'))):
                save_settings({'output_root':str(selected)})
                actual=default_target('chat','synthetic-output.txt',read_settings()['output_root'])
                actual.write_text('Synthetic acceptance artifact',encoding='utf-8')
                self.assertEqual(actual,selected/'CHAT_OUT/synthetic-output.txt')
                self.assertEqual(actual.read_text(),'Synthetic acceptance artifact')
                self.assertEqual(output_root(read_settings()['output_root']),selected)
                self.assertFalse((root/'portable-default/CHAT_OUT/synthetic-output.txt').exists())
