"""FLUX model choices and exact CPU subprocess routing without large weights."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

import ttv.image.flux_backend as flux_backend
import ttv.models.studio_models as studio_models


class FluxBackendTests(unittest.TestCase):
    def setUp(self):
        self.temporary=tempfile.TemporaryDirectory();self.addCleanup(self.temporary.cleanup)
        self.root=Path(self.temporary.name)
        self.home_patch=patch('ttv.image.flux_backend.home',return_value=self.root)
        self.home_patch.start();self.addCleanup(self.home_patch.stop)

    def test_each_variant_is_installed_only_with_its_own_weights_and_shared_components(self):
        (self.root/"runtime").mkdir();flux_backend.cli().write_bytes(b"runtime")
        for key in ("encoder","vae","flux-klein-4b-q4"):
            target=flux_backend.component(key);target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(b"weight")
        card=flux_backend.model_dir("flux-klein-4b-q4")/"flux-model.json"
        card.write_text('{}')
        with patch.dict(flux_backend.FILES,{key:(*entry[:3],len(b"weight"),entry[4])
                                             for key,entry in flux_backend.FILES.items()}):
            self.assertTrue(studio_models.installed("flux-klein-4b-q4"))
            self.assertFalse(studio_models.installed("flux-klein-base-4b-q4"))

    def test_selected_variant_generates_two_distinct_cpu_outputs_with_reference(self):
        identifier="flux-klein-4b-q4"
        folder=flux_backend.model_dir(identifier);folder.mkdir()
        (folder/"flux-model.json").write_text(json.dumps({"id":identifier}))
        source=self.root/"source.png";Image.new("RGB",(64,64),"red").save(source)
        calls=[];updates=[]
        def run(command,report,cancelled,timeout):
            calls.append(command)
            self.assertIn("cpu",command)
            self.assertEqual(command[command.index("--diffusion-model")+1],str(flux_backend.component(identifier)))
            self.assertEqual(command[command.index("-r")+1],str(source))
            report(0.,"sampling step 1/4")
            report(0.,"|============> 1/4 - 86.56s/it - ETA 04:19")
            report(0.,"memory report after sampling")
            Image.new("RGB",(64,64),"blue").save(command[command.index("-o")+1])
        with patch('ttv.image.flux_backend.installed',return_value=True),patch('ttv.core.optional_engines._run',side_effect=run):
            flux_backend.generate(source,self.root/"result.png","change to blue","",10,64,64,2,
                                  lambda f,m:updates.append((f,m)),lambda:False,model_dir_path=folder)
        self.assertEqual(len(calls),2)
        self.assertEqual([call[call.index("--seed")+1] for call in calls],["10","11"])
        self.assertTrue((self.root/"result.png").is_file())
        self.assertTrue((self.root/"result-02.png").is_file())
        self.assertFalse((self.root/"result.json").exists())
        self.assertTrue(any(.1 < fraction < .2 for fraction,_ in updates))
        self.assertEqual([f for f,_ in updates],sorted(f for f,_ in updates))
        self.assertEqual(updates[-1][0],1.)


if __name__=="__main__":unittest.main()
