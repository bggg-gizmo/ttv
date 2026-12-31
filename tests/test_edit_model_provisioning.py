"""Protect portable assets and FAT32 compatibility before large downloads."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import provision_image_edit_models as provisioner


class EditModelProvisioning(unittest.TestCase):
    def test_packaged_model_manifest_refreshes_even_if_size_does_not_change(self):
        from tools.build_portable import copy_tree
        with tempfile.TemporaryDirectory() as folder:
            source=Path(folder)/'source';target=Path(folder)/'packaged'
            source.mkdir();target.mkdir()
            (source/'model.json').write_bytes(b'{"id":"mage"}')
            (target/'model.json').write_bytes(b'{"id":"old!"}')
            self.assertEqual((source/'model.json').stat().st_size,(target/'model.json').stat().st_size)
            with contextlib.redirect_stdout(io.StringIO()):copy_tree(source,target,verify_content=True)
            self.assertEqual((target/'model.json').read_bytes(),(source/'model.json').read_bytes())

    def test_concurrent_installer_is_rejected_and_lock_recovers(self):
        from ttv.core.edit_asset_lock import installation_slot
        with tempfile.TemporaryDirectory() as folder:
            with installation_slot(folder):
                with self.assertRaisesRegex(RuntimeError,'Another'):
                    with installation_slot(folder):self.fail('A second writer acquired the asset lock')
            with installation_slot(folder):pass

    def fixture(self, folder):
        root = Path(folder) / 'models'
        root.mkdir()
        component = dict(size=4, sha256=hashlib.sha256(b'good').hexdigest(),
                         revision='a'*40, repo='example/editor', file='model.gguf',
                         local_file='weights/model.gguf')
        manifest = dict(models={'editor': dict(components=['diffusion'])},
                        components={'diffusion': component}, sources=[])
        path = Path(folder) / 'manifest.json'
        path.write_text(json.dumps(manifest), encoding='utf-8')
        return root, path, manifest

    def test_plan_preserves_partial_and_does_not_certify_inference(self):
        with tempfile.TemporaryDirectory() as folder:
            root, manifest, _ = self.fixture(folder)
            partial = root / 'weights/model.gguf.download'
            partial.parent.mkdir()
            partial.write_bytes(b'go')
            with patch.object(provisioner, 'MANIFEST', manifest), \
                 patch.object(provisioner, 'download') as download, \
                 contextlib.redirect_stdout(io.StringIO()):
                result = provisioner.provision(root, ['editor'], plan=True)
            download.assert_not_called()
            self.assertEqual(result['remaining_download_bytes'], 2)
            self.assertEqual(partial.read_bytes(), b'go')
            self.assertFalse(result['weights_verified'])
            self.assertFalse(result['inference_verified'])
            self.assertFalse(result['packaged_verified'])
            self.assertFalse((root / 'MODEL-ASSETS.json').exists())

    def test_bad_existing_weights_are_preserved_without_download(self):
        with tempfile.TemporaryDirectory() as folder:
            root, manifest, _ = self.fixture(folder)
            target = root / 'weights/model.gguf'
            target.parent.mkdir()
            target.write_bytes(b'bad!')
            with patch.object(provisioner, 'MANIFEST', manifest), \
                 patch.object(provisioner, 'download') as download:
                with self.assertRaisesRegex(ValueError, 'preserved'):
                    provisioner.provision(root, ['editor'])
            self.assertEqual(target.read_bytes(), b'bad!')
            download.assert_not_called()

    def test_oversized_component_is_rejected_before_download(self):
        with tempfile.TemporaryDirectory() as folder:
            _, _, manifest = self.fixture(folder)
            manifest['components']['diffusion']['size'] = 2**32
            with self.assertRaisesRegex(ValueError, 'FAT32'):
                provisioner.select(manifest, ['editor'])

    def test_destination_cannot_escape_selected_root(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(ValueError, 'inside'):
                provisioner.destination(Path(folder), '../elsewhere/model.gguf')


if __name__ == '__main__':
    unittest.main()
