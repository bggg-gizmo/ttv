"""Non-executing archive fixtures; these do not establish frozen functionality."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]


class DistributionUpdateTests(unittest.TestCase):
    def bundle(self, root, replace_dependency=False):
        prepared, assets = root / 'prepared', root / 'assets'
        assets.mkdir(); (prepared / 'portable/distribution').mkdir(parents=True)
        source = 'a' * 40
        old = b'old non-executing test fixture'
        new = b'new non-executing test fixture'
        dependency = b'existing reusable test bytes'
        build = json.dumps(dict(source_commit=source)).encode()
        manifests = []
        for name, files in [
            ('TTV-base', {'app/BGGremlin-TTV.exe': old, 'app/dependency.bin': dependency, 'Start-TTV.cmd': b'fixture launcher'}),
            ('TTV-update', dict({'app/BGGremlin-TTV.exe': new, 'app/build-manifest.json': build}, **({'app/dependency.bin': b'updated dependency'} if replace_dependency else {}))),
        ]:
            part = assets / (name + '.zip.part01')
            with zipfile.ZipFile(part, 'w') as archive:
                for key, value in files.items(): archive.writestr(key, value)
            digest = hashlib.sha256(part.read_bytes()).hexdigest()
            manifest = dict(name=name, archive=name+'.zip', archive_sha256=digest,
                            parts=[dict(name=part.name, bytes=part.stat().st_size, sha256=digest)])
            path = 'portable/distribution/' + name + '.json'
            (prepared/path).write_text(json.dumps(manifest), encoding='utf-8')
            manifests.append(path)
        index = dict(format=2, application='BGGremlin-TTV', repository='bggg-gizmo/ttv', branch='main',
                     source_commit=source, runtime_build='fixture', executable_build='fixture',
                     executable_component='TTV-update', executable_bytes=len(new),
                     executable_sha256=hashlib.sha256(new).hexdigest(),
                     build_manifest_sha256=hashlib.sha256(build).hexdigest(),
                     restore_script='portable/Restore-TTV.ps1', verification_report='verification.json', components=manifests)
        (prepared/'portable/distribution/distribution.json').write_text(json.dumps(index), encoding='utf-8')
        (prepared/'verification.json').write_text(json.dumps(dict(ok=True, frozen=True, fixture_only=True)), encoding='utf-8')
        shutil.copy2(ROOT/'portable/Restore-TTV.ps1', prepared/'portable/Restore-TTV.ps1')
        existing = root/'source.bin'; existing.write_bytes(dependency)
        reuse = root/'reuse.json'; reuse.write_text(json.dumps({'app/dependency.bin': str(existing)}), encoding='utf-8')
        return prepared, assets, reuse, existing, new

    def run_bootstrap(self, root, prepared, assets, reuse):
        env = os.environ.copy()
        classic = Path(env.get('SystemRoot', 'C:/Windows'))/'System32/WindowsPowerShell/v1.0/Modules'
        env['PSModulePath'] = str(classic) + ';' + env.get('PSModulePath', '')
        return subprocess.run(['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                               str(ROOT/'portable/Bootstrap-TTV.ps1'), '-Destination', str(root/'installed'),
                               '-Cache', str(root/'cache'), '-PreparedBundle', str(prepared),
                               '-PartRoots', str(assets), '-ReuseFileMap', str(reuse)],
                              capture_output=True, text=True, timeout=90, env=env)

    def test_overlay_is_last_and_correct_executable_is_installed(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); prepared,assets,reuse,existing,new=self.bundle(root)
            done=self.run_bootstrap(root,prepared,assets,reuse)
            self.assertEqual(done.returncode,0,done.stdout+done.stderr)
            self.assertEqual((root/'installed/app/BGGremlin-TTV.exe').read_bytes(),new)
            self.assertTrue(os.path.samefile(existing,root/'installed/app/dependency.bin'))
            self.assertTrue((assets/'TTV-base.zip.part01').is_file())
            self.assertFalse((root/'installed.installing').exists())

    def test_overlay_replacement_does_not_modify_shared_source(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); prepared,assets,reuse,existing,new=self.bundle(root,True)
            original=existing.read_bytes()
            done=self.run_bootstrap(root,prepared,assets,reuse)
            self.assertEqual(done.returncode,0,done.stdout+done.stderr)
            self.assertEqual(existing.read_bytes(),original)
            self.assertEqual((root/'installed/app/dependency.bin').read_bytes(),b'updated dependency')
            self.assertFalse(os.path.samefile(existing,root/'installed/app/dependency.bin'))

    def test_existing_installation_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); prepared,assets,reuse,existing,new=self.bundle(root)
            target=root/'installed';target.mkdir();(target/'keep.txt').write_text('preserve')
            done=self.run_bootstrap(root,prepared,assets,reuse)
            self.assertNotEqual(done.returncode,0)
            self.assertEqual((target/'keep.txt').read_text(),'preserve')

    def test_bad_part_is_rejected_before_installation(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); prepared,assets,reuse,existing,new=self.bundle(root)
            (assets/'TTV-update.zip.part01').write_bytes(b'corrupt fixture')
            done=self.run_bootstrap(root,prepared,assets,reuse)
            self.assertNotEqual(done.returncode,0)
            self.assertFalse((root/'installed').exists())

    def test_legacy_standalone_executable_index_still_installs(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); prepared,assets,reuse,existing,new=self.bundle(root)
            path=prepared/'portable/distribution/distribution.json'
            index=json.loads(path.read_text()); index['format']=1
            index.pop('executable_component');index['components']=index['components'][:1]
            index.update(executable_path='legacy.exe',build_manifest='legacy-build.json')
            (prepared/'legacy.exe').write_bytes(new)
            (prepared/'legacy-build.json').write_text(json.dumps(dict(source_commit=index['source_commit'])))
            path.write_text(json.dumps(index))
            done=self.run_bootstrap(root,prepared,assets,reuse)
            self.assertEqual(done.returncode,0,done.stdout+done.stderr)
            self.assertEqual((root/'installed/app/BGGremlin-TTV.exe').read_bytes(),new)

    def test_wrong_final_executable_hash_blocks_finalization(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); prepared,assets,reuse,existing,new=self.bundle(root)
            path=prepared/'portable/distribution/distribution.json'
            index=json.loads(path.read_text());index['executable_sha256']='0'*64
            path.write_text(json.dumps(index))
            done=self.run_bootstrap(root,prepared,assets,reuse)
            self.assertNotEqual(done.returncode,0)
            self.assertFalse((root/'installed').exists())
