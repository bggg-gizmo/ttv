"""Checks performed inside the packaged application, not a source interpreter."""
from __future__ import annotations
import http.cookiejar
import io
import json
import os
from pathlib import Path
import secrets
import sys
import time
import traceback
import urllib.request


def verify(destination, serve=False, layout_only=False):
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    os.environ.update(APPDATA=str(destination/'settings'),LOCALAPPDATA=str(destination/'local'),QT_QPA_PLATFORM='offscreen')
    report = {"ok": False, "frozen": bool(getattr(sys, "frozen", False)), "checks": [], "external_phone_connection_verified": False}
    door = None
    try:
        from PySide6.QtWidgets import QApplication, QTabWidget,QSplitter,QScrollArea
        from ttv.ui.desktop import Studio
        app = QApplication.instance() or QApplication([])
        window = Studio()
        tabs = window.findChild(QTabWidget, "studioTabs")
        report["tabs"] = [tabs.tabText(i) for i in range(tabs.count())]
        from ttv.ui.native_studios import TAB_NAMES
        assert report["tabs"] == TAB_NAMES
        assert not window.phone.is_on
        assert not window.agent_studio.read.isChecked() and not window.agent_studio.write.isChecked()
        assert window.audio_output is not None and window.player.audioOutput()==window.audio_output
        adapters=window.image_studio.adapter_pick
        report["image_adapters"]=[adapters.itemText(i) for i in range(1,adapters.count())]
        assert any("Hyper-SD15" in name for name in report["image_adapters"]),report["image_adapters"]
        report["checks"].append("Bundled LoRA appears in the native Image Studio dropdown")
        window.resize(1250,850);window.show();window.studio_tabs.setCurrentWidget(window.image_studio);app.processEvents()
        page=window.workflow_sidebar.currentWidget();panel=window.image_studio
        assert not page.findChildren(QSplitter) and not page.findChildren(QScrollArea)
        assert page.isAncestorOf(panel.pipeline_pick) and page.isAncestorOf(panel.style_pick)
        assert page.isAncestorOf(panel.lora) and page.isAncestorOf(panel.embedding_pick)
        assert panel.workspace_splitter.count()==3 and window.sidebar_scroll.verticalScrollBar().maximum()>0
        before=panel.workspace_splitter.sizes();handle=panel.workspace_splitter.handle(1)
        panel.workspace_splitter.moveSplitter(handle.y()+30,1);app.processEvents()
        assert panel.workspace_splitter.sizes()[0]>before[0]
        report['checks'].append('One scrolling settings sidebar; settings remain there; three resizable main working areas; normal audio output remains enabled')
        if layout_only:
            for index in range(window.studio_tabs.count()):
                window.studio_tabs.setCurrentIndex(index);app.processEvents()
                window.workflow_sidebar.refresh_extent();app.processEvents()
                sidebar=window.workflow_sidebar;layout=sidebar.currentWidget().layout()
                expected=layout.totalHeightForWidth(sidebar.width()) if layout.hasHeightForWidth() else layout.sizeHint().height()
                assert abs(sidebar.height()-max(1,expected))<=2,window.studio_tabs.tabText(index)
                preceding=window.voice_sidebar if window.voice_sidebar.isVisible() else sidebar
                assert window.phone_sidebar_toggle.y()-(preceding.y()+preceding.height())<=20
                assert window.sidebar_logo.height()==52 and not window.phone.is_on
            report['checks'].append(f'All {tabs.count()} sidebars fit the active page and keep consecutive controls together without stretch gaps')
            editor=window.image_edit_studio;window.studio_tabs.setCurrentWidget(editor);app.processEvents()
            from ttv.image.image_edit_widgets import ProgressivePrompt
            assert isinstance(editor.prompt,ProgressivePrompt)
            editor.prompt.clear();assert editor.prompt.toPlainText()=='' and editor.prompt.ghost_fraction()>0
            editor.prompt.setPlainText('Correct the hat.');assert editor.prompt.ghost_fraction()>0
            assert editor.prompt.toPlainText()=='Correct the hat.'
            from PySide6.QtWidgets import QFileDialog
            from unittest.mock import patch
            metadata_before=editor.save_metadata.isChecked();prompt_file=destination/'manual-prompt.json'
            with patch.object(QFileDialog,'getSaveFileName',return_value=(str(prompt_file),'JSON')):editor.save_prompt_json()
            assert json.loads(prompt_file.read_text(encoding='utf-8'))['prompt']=='Correct the hat.'
            assert editor.save_metadata.isChecked()==metadata_before
            assert editor.edit_source_action.height()>=40 and editor.edit_intent.height()>=40
            from ttv.image.image_edit_operations import protected_composite
            from PIL import Image
            source=destination/'region-source.png';proposal=destination/'region-proposal.png';mask=destination/'region-mask.png'
            Image.new('RGB',(64,64),'red').save(source);Image.new('RGB',(64,64),'blue').save(proposal)
            selection=Image.new('L',(64,64));selection.paste(255,(0,0,16,16));selection.save(mask)
            protected,_=protected_composite(source,proposal,mask)
            assert protected.getpixel((2,2))==(0,0,255) and protected.getpixel((40,40))==(255,0,0)
            report['checks'].append('Native edit workflow, progressive non-submitted guidance, separate manual JSON export and protected-region compositor work in the active runtime')
            report.update(ok=True,layout_only=True,previous_backend_evidence='af8bb75 unchanged SD/FLUX; 19258af actual Mage; protected composite verified separately')
            window.close()
            return 0
        window.close()
        report["checks"].append(f"All {len(TAB_NAMES)} native Qt studios loaded with phone access OFF")

        from ttv.phone.phone_server import PhoneDoor, hash_passphrase
        from PIL import Image
        from ttv.media.media_studio import render_gif
        phrase = secrets.token_urlsafe(24)
        door = PhoneDoor(destination / "test-server", hash_passphrase(phrase), port=0, tls=False)
        url = door.start()
        client = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

        def call(path, body=None):
            request = urllib.request.Request(url+path, data=json.dumps(body).encode() if body is not None else None,
                                             headers={"Content-Type": "application/json"})
            return client.open(request, timeout=30)
        with call("/unlock", {"passphrase": phrase}) as response:
            assert response.status == 200
        for path in ("/", "/studio.js", "/studio.css", "/api/catalogue"):
            with call(path) as response:
                assert response.status == 200 and response.read()
        report["checks"].append("Packaged backend served authenticated HTML, JavaScript, CSS and catalogue")
        frames = []
        for color in ("navy", "orange", "green"):
            data = io.BytesIO()
            Image.new("RGB", (160, 120), color).save(data, "PNG")
            request = urllib.request.Request(url+"/api/upload", data.getvalue(), headers={"X-Filename": "sample.png"})
            with client.open(request, timeout=30) as response:
                frames.append(json.load(response))
        with call("/api/jobs", {"kind": "meme", "source": frames[0]["id"], "settings": {"width": 320, "texts": [{"text": "USB BACKEND WORKS", "x": .5, "y": .1, "w": .94, "size": 24}]}}) as response:
            job = json.load(response)
        for _ in range(100):
            with call("/api/jobs/"+job["id"]) as response:
                job = json.load(response)
            if job["status"] not in ("running", "queued"):
                break
            time.sleep(.1)
        assert job["status"] == "complete", job
        with call(job["result"]["assets"][0]["url"]) as response:
            (destination / "packaged-meme.png").write_bytes(response.read())
        render_gif([door.service.resolve(a["id"]) for a in frames], destination / "packaged-animation.gif", {"width": 160, "delay": 100, "pingpong": True})
        report["checks"].append("Actual uploads, queued meme PNG and animated GIF exports")
        from ttv.chat.document_context import read_document
        sample=destination/"test-document.json";sample.write_text('{"project":"TTV"}',encoding="utf-8")
        assert "TTV" in read_document(sample)
        import pypdf
        report["checks"].append("Packaged document reader and PDF dependency loaded")
        import ttv.models.studio_models as studio_models
        report["models"] = [{"id": m["id"], "installed": m["installed"]} for m in studio_models.catalogue()]
        from ttv.image.image_engine import image_python
        from ttv.media.neural_avatar import neural_python
        import subprocess
        for interpreter, packages in ((image_python(), "import torch,diffusers,transformers,peft;print(torch.__version__,diffusers.__version__)"),
                                      (neural_python(), "import torch,cv2,scipy;print(torch.__version__)")):
            result = subprocess.run([str(interpreter), "-B", "-c", packages], capture_output=True, text=True, timeout=180,
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            if result.returncode:
                raise RuntimeError(interpreter.name+": "+result.stderr[-3000:])
            report["checks"].append("Relocated CPU backend loaded: "+result.stdout.strip())
        report["ok"] = True
        if serve:
            (destination / "browser-test-access.json").write_text(json.dumps({"url": url, "phrase": phrase}), encoding="utf-8")
            (destination / "packaged-studio-verification.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
            while not (destination / "stop-server").exists():
                time.sleep(.5)
    except Exception:
        report["error"] = traceback.format_exc()
    finally:
        if door:
            door.stop()
        (destination / "packaged-studio-verification.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return 0 if report["ok"] else 1
