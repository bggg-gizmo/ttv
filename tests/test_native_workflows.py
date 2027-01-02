"""Actual native/offline exports and durable conversation/routing boundaries."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from PIL import Image
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QPoint, QPointF, Qt, QCoreApplication, QEvent
from PySide6.QtGui import QWheelEvent
from ttv.chat.persona_chat import PersonaLibrary,fit_context
from ttv.chat.model_router import choose


class NativeWorkflows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
        self.environment=patch.dict(os.environ,{"APPDATA":str(self.root/"settings"),"LOCALAPPDATA":str(self.root/"local"),"TTV_OUTPUT_ROOT":str(self.root/"OUTPUTS"),"TTV_ENGINE_ROOT":str(self.root/"engines")})
        self.environment.start();self.addCleanup(self.environment.stop)
        from ttv.ui.desktop import Studio
        with patch("socket.socket.bind",side_effect=AssertionError("Native startup must not bind a listener")):
            self.window=Studio(playback_device=False)
        self.addCleanup(self.dispose_window,self.window)
    def dispose_window(self,window):
        # close() hides a Qt top-level window; it does not destroy its native
        # multimedia devices. Release them before the next test creates Studio.
        window.close();window.deleteLater()
        QCoreApplication.sendPostedEvents(None,QEvent.Type.DeferredDelete)
        self.app.processEvents()
    def wait(self,panel):
        deadline=time.monotonic()+20
        while panel.active and time.monotonic()<deadline:self.app.processEvents();time.sleep(.02)
        self.assertFalse(panel.active,panel.status.text())
        self.assertFalse(self.window.phone.is_on)
    def test_all_native_tabs_exist_and_phone_is_off(self):
        from ttv.ui.native_studios import TAB_NAMES
        self.assertEqual([self.window.studio_tabs.tabText(i) for i in range(self.window.studio_tabs.count())],TAB_NAMES)
        self.assertFalse(self.window.phone.is_on)
        self.assertEqual(self.window.chat_studio.card["mode"],"chat")
        self.assertFalse(self.window.chat_studio.card.get("image"))
    def test_sidebar_follows_tab_and_uses_the_real_studio_controls(self):
        panel=self.window.image_studio;self.window.studio_tabs.setCurrentWidget(panel)
        self.assertTrue(self.window.voice_sidebar.isHidden())
        page=self.window.workflow_sidebar.currentWidget()
        self.assertTrue(page.isAncestorOf(panel.pipeline_pick))
        self.assertTrue(page.isAncestorOf(panel.adapter_pick))
        self.window.studio_tabs.setCurrentWidget(self.window.agent_studio)
        page=self.window.workflow_sidebar.currentWidget()
        self.assertTrue(page.isAncestorOf(self.window.agent_studio.models))
        self.window.studio_tabs.setCurrentIndex(0)
        self.assertFalse(self.window.voice_sidebar.isHidden())
        self.assertFalse(self.window.phone.is_on)

    def test_image_sidebar_reclaims_hidden_controls_and_preserves_actual_widgets(self):
        panel=self.window.image_studio;self.window.studio_tabs.setCurrentWidget(panel)
        self.app.processEvents();page=self.window.workflow_sidebar.currentWidget()
        self.assertTrue(page.isAncestorOf(panel.style_pick));self.assertTrue(page.isAncestorOf(panel.model_dir))
        self.assertTrue(page.isAncestorOf(panel.embedding_pick));self.assertTrue(page.isAncestorOf(panel.look))
        panel.mode.setCurrentIndex(panel.mode.findData('text'));panel.custom_dimensions.setChecked(False)
        self.assertTrue(panel.sidebar_sections.sections['Source and mask'][0].isHidden())
        self.assertTrue(panel.width_px.parentWidget().isHidden())
        panel.custom_dimensions.setChecked(True);self.assertFalse(panel.width_px.parentWidget().isHidden())
        panel.mode.setCurrentIndex(panel.mode.findData('masked'))
        self.assertFalse(panel.sidebar_sections.sections['Source and mask'][0].isHidden())
        self.assertEqual(self.window.sidebar_logo.height(),52);self.assertTrue(self.window.phone_sidebar_group.isHidden())
        self.window.phone_sidebar_toggle.setChecked(True);self.assertFalse(self.window.phone_sidebar_group.isHidden())
        self.assertFalse(self.window.phone.is_on)
        self.window.studio_tabs.setCurrentIndex(0);self.assertEqual(self.window.sidebar_logo.height(),52)

    def test_all_sidebars_fit_their_active_controls_without_stretch_gaps(self):
        self.window.resize(1250,850);self.window.show();self.app.processEvents()
        for index in range(self.window.studio_tabs.count()):
            self.window.studio_tabs.setCurrentIndex(index);self.app.processEvents()
            self.window.workflow_sidebar.refresh_extent();self.app.processEvents()
            panel=self.window.workflow_sidebar;layout=panel.currentWidget().layout()
            expected=layout.totalHeightForWidth(panel.width()) if layout.hasHeightForWidth() else layout.sizeHint().height()
            self.assertLessEqual(abs(panel.height()-max(1,expected)),2,self.window.studio_tabs.tabText(index))
            preceding=self.window.voice_sidebar if self.window.voice_sidebar.isVisible() else panel
            gap=self.window.phone_sidebar_toggle.y()-(preceding.y()+preceding.height())
            self.assertLessEqual(gap,20,self.window.studio_tabs.tabText(index))
            self.assertEqual(self.window.sidebar_logo.height(),52)

    def test_sidebar_scrolls_while_main_working_areas_resize_with_mouse(self):
        from PySide6.QtTest import QTest
        from PySide6.QtWidgets import QSplitter,QScrollArea
        panel=self.window.image_studio;self.window.resize(1250,850);self.window.show()
        self.window.studio_tabs.setCurrentWidget(panel);self.app.processEvents()
        page=self.window.workflow_sidebar.currentWidget()
        self.assertEqual(page.findChildren(QSplitter),[]);self.assertEqual(page.findChildren(QScrollArea),[])
        self.assertGreater(self.window.sidebar_scroll.verticalScrollBar().maximum(),0)
        before=panel.workspace_splitter.sizes();handle=panel.workspace_splitter.handle(1);start=handle.rect().center()
        QTest.mousePress(handle,Qt.MouseButton.LeftButton,pos=start)
        QTest.mouseMove(handle,start+QPoint(0,40),delay=30)
        QTest.mouseRelease(handle,Qt.MouseButton.LeftButton,pos=start+QPoint(0,40));self.app.processEvents()
        after=panel.workspace_splitter.sizes()
        self.assertGreater(after[0],before[0]);self.assertLess(after[1],before[1])
        self.assertTrue(page.isAncestorOf(panel.pipeline_pick));self.assertTrue(page.isAncestorOf(panel.style_pick))

    def test_image_options_and_sidebar_sections_survive_restart(self):
        panel=self.window.image_studio;edit=self.window.image_edit_studio
        panel.steps.setValue(17);panel.cpu_threads.setValue(1);panel.custom_dimensions.setChecked(True)
        panel.width_px.setValue(320);panel.height_px.setValue(256);panel.save_draft()
        panel.extra_adapters.add_row(dict(file='test-extra.safetensors',scale=.6))
        panel.outpaint_margins['left'].setValue(96);panel.save_draft()
        panel.workspace_splitter.setSizes([180,320,130]);panel.save_draft()
        edit.workspace_splitter.setSizes([220,250,160]);edit.save_draft()
        saved_workspace=panel.workspace_splitter.sizes();saved_edit_workspace=edit.workspace_splitter.sizes()
        edit.steps.setValue(23);edit.save_draft()
        self.window.persist_sidebar_section('Image Studio/Generation',False)
        self.window.close()
        from ttv.ui.desktop import Studio
        from PySide6.QtWidgets import QToolButton
        other=Studio(playback_device=False);self.addCleanup(self.dispose_window,other)
        self.assertEqual(other.image_studio.steps.value(),17);self.assertEqual(other.image_edit_studio.steps.value(),23)
        self.assertEqual(other.image_studio.dimensions(),(320,256));self.assertEqual(other.image_studio.cpu_threads.value(),1)
        self.assertEqual(other.image_studio.extra_adapters.draft_entries(),[dict(file='test-extra.safetensors',scale=.6)])
        self.assertEqual(other.image_studio.outpaint_margins['left'].value(),96)
        self.assertEqual(other.image_edit_studio.extra_adapters.draft_entries(),[])
        self.assertEqual(other.image_studio.saved_workspace_sizes,saved_workspace)
        self.assertEqual(other.image_edit_studio.saved_workspace_sizes,saved_edit_workspace)
        page=other.workflow_sidebar.widget(other.workflow_sidebar.pages[other.image_studio])
        toggle=next(button for button in page.findChildren(QToolButton) if button.text()=='Generation')
        self.assertFalse(toggle.isChecked());self.assertFalse(other.image_studio.save_metadata.isChecked())

    def test_saved_sidebar_width_does_not_shrink_between_tab_changes(self):
        self.window.resize(1214,800);self.window.show();self.app.processEvents()
        self.window.studio_tabs.setCurrentWidget(self.window.image_studio);self.app.processEvents()
        available=self.window.workflow_splitter.width()-self.window.workflow_splitter.handleWidth()
        self.window.workflow_splitter.setSizes([310,available-310]);self.window.persist_sidebar_width()
        saved=self.window.workflow_splitter.sizes()[0]
        for _ in range(3):
            self.window.studio_tabs.setCurrentWidget(self.window.chat_studio)
            self.window.studio_tabs.setCurrentWidget(self.window.image_studio);self.app.processEvents()
        self.assertLessEqual(abs(self.window.workflow_splitter.sizes()[0]-saved),2)
    def test_agent_tab_dispatch_and_session_permissions(self):
        panel=self.window.agent_studio
        workspace=self.root/'approved-agent-workspace';workspace.mkdir()
        self.assertFalse(panel.read.isChecked());self.assertFalse(panel.write.isChecked())
        panel.models.addItem('Selected fixture model','fixture-model');panel.models.setCurrentIndex(panel.models.count()-1)
        panel.workspace.setText(str(workspace));panel.mode.setCurrentIndex(panel.mode.findData('task'))
        panel.read.setChecked(True);panel.write.setChecked(True)
        panel.task_text.setPlainText('Create the output');panel.expected_path.setText('result.txt');panel.expected_text.setText('actual output')
        replies=['{"tool":"write_file","arguments":{"path":"result.txt","content":"actual output"}}','{"answer":"Written"}']
        with patch('ttv.chat.persona_chat.complete',side_effect=replies):
            panel.run_agent();self.wait(panel)
        self.assertEqual((workspace/'result.txt').read_text(),'actual output')
        self.assertTrue(json.loads(panel.result.toPlainText())['verified'])
        self.assertTrue(panel.broker.revoked)
        panel.load_agent();self.assertFalse(panel.read.isChecked());self.assertFalse(panel.write.isChecked())
    def test_wheel_over_closed_selector_does_not_change_model(self):
        combo=self.window.chat_studio.role
        combo.setCurrentIndex(0)
        event=QWheelEvent(QPointF(5,5),QPointF(5,5),QPoint(0,0),QPoint(0,-120),
                          Qt.MouseButton.NoButton,Qt.KeyboardModifier.NoModifier,Qt.ScrollPhase.ScrollUpdate,False)
        self.app.sendEvent(combo,event)
        self.assertEqual(combo.currentIndex(),0)
    def test_meme_and_animated_gif_save_to_visible_folders_without_server(self):
        meme=self.window.meme_studio;meme.use_template();meme.caption.setPlainText("NATIVE EXPORT")
        meme.generate();self.wait(meme)
        files=list((self.root/"OUTPUTS/MEME_OUT").glob("*.png"));self.assertEqual(len(files),1)
        with Image.open(files[0]) as image:self.assertEqual(image.size,(600,600))
        self.assertIn(str(files[0]).casefold(),meme.status.text().casefold());self.assertEqual(meme.progress.value(),100)
        self.assertIn("%p%",meme.progress.format());self.assertFalse(meme.progress.property("ttvActive"))
        gif=self.window.gif_studio
        gif.received([meme.source,self.window.local_studio.gallery()[0]]);gif.generate();self.wait(gif)
        outputs=list((self.root/"OUTPUTS/GIF_OUT").glob("*.gif"));self.assertEqual(len(outputs),1)
        with Image.open(outputs[0]) as image:self.assertGreaterEqual(image.n_frames,2)
        self.assertIsNotNone(gif.movie)
        self.assertTrue(gif.movie.isValid())

    def test_meme_blank_canvas_click_does_not_move_selected_text(self):
        pane=self.window.meme_studio;pane.use_template()
        before=[(item["x"],item["y"]) for item in pane.texts]
        canvas=pane.canvas
        class Click:
            def position(self):return QPointF(canvas.width()/2,canvas.height()/2)
        canvas.mousePressEvent(Click())
        self.assertEqual([(item["x"],item["y"]) for item in pane.texts],before)
    def test_avatar_and_fifteen_exchanges_survive_card_edits(self):
        library=self.window.local_studio.library
        card=library.save(dict(name="Rowan",mode="persona",image="a"*32,user_avatar="b"*32,routing=False,auto_memory=False))
        received=[]
        def reply(messages,*args,**kwargs):received.append(messages);return "Remembered reply"
        with patch('ttv.chat.persona_chat.complete',side_effect=reply):
            for i in range(15):card=library.chat(card["id"],f"Remember fact {i}","selected",lambda *_:None,lambda:False)
        self.assertEqual(len(card["messages"]),30)
        self.assertIn("Remember fact 0",str(received[-1]))
        library.save(dict(id=card["id"],name="Renamed"));stored=library.get(card["id"])
        self.assertEqual(len(stored["messages"]),30);self.assertEqual(stored["user_avatar"],"b"*32)
    def test_context_preserves_memory_and_latest_turn_without_mutating_history(self):
        messages=[dict(role="system",content="PINNED FACT"),*[dict(role="user" if i%2==0 else "assistant",content="x"*80) for i in range(12)]]
        fitted,info=fit_context(messages,lambda ms:sum(len(m["content"]) for m in ms),600,100)
        self.assertEqual(fitted[0]["content"],"PINNED FACT");self.assertIsNotNone(info["omitted_messages"])
        self.assertEqual(len(messages),13);self.assertEqual(fitted[-1],messages[-1])
    def test_coding_handoff_uses_installed_specialist_and_can_be_disabled(self):
        models=[dict(id="roleplay",name="Roleplay",kind="chat",installed=True,unrestricted=True,capabilities=["chat"],priority=20),
                dict(id="coder",name="Coder",kind="chat",installed=True,unrestricted=True,capabilities=["code"],priority=30)]
        result=choose("Build a website with HTML and CSS","roleplay",models)
        self.assertEqual(result["model"],"coder");self.assertTrue(result["changed"])
        self.assertEqual(choose("Build a website","roleplay",models,enabled=False)["model"],"roleplay")
        models[1]["installed"]=False;self.assertEqual(choose("Build a website","roleplay",models)["model"],"roleplay")

    def test_selected_chat_model_is_used_even_when_old_routing_flag_is_saved(self):
        library=self.window.local_studio.library
        card=library.save(dict(name="Selected",mode="chat",routing=True,auto_memory=False))
        used=[]
        def reply(messages,model_id,*args,**kwargs):used.append(model_id);return dict(text="Here is a page",context={},usage={})
        with patch('ttv.chat.persona_chat.complete',side_effect=reply):
            library.chat(card["id"],"Build a website","dolphin-3b",lambda *_:None,lambda:False)
        self.assertEqual(used,["dolphin-3b"])

    def test_coding_handoff_requires_a_new_explicit_opt_in(self):
        library=self.window.local_studio.library
        card=library.save(dict(name="Opted in",mode="chat",allow_handoffs=True,auto_memory=False))
        used=[]
        models=[dict(id="dolphin-3b",name="Dolphin",kind="chat",installed=True,unrestricted=True,capabilities=["chat"],priority=20),
                dict(id="coder-7b-unrestricted",name="Coder",kind="chat",installed=True,unrestricted=True,capabilities=["code"],priority=30)]
        def reply(messages,model_id,*args,**kwargs):used.append(model_id);return dict(text="<html>Done</html>",context={},usage={})
        with patch('ttv.chat.persona_chat.complete',side_effect=reply),patch('ttv.models.studio_models.catalogue',return_value=models):
            updated=library.chat(card["id"],"Build a website with CSS","dolphin-3b",lambda *_:None,lambda:False)
        self.assertEqual(used,["coder-7b-unrestricted"])
        self.assertTrue(updated["last_route"]["changed"])
        self.assertEqual(updated["messages"][-1]["model"],"coder-7b-unrestricted")

    def test_typing_indicator_does_not_rebuild_or_scroll_chat(self):
        pane=self.window.chat_studio
        pane.pending_text="A message awaiting an answer"
        pane.show_card()
        original=pane.history.toHtml()
        pane.typing_label.show()
        pane.update_typing()
        self.assertEqual(pane.history.toHtml(),original)
        self.assertIn("typing",pane.typing_label.text())

    def test_saved_conversation_refresh_preserves_reading_position(self):
        pane=self.window.chat_studio
        pane.history.setFixedHeight(120)
        pane.card=pane.service.library.save(dict(pane.card,messages=[
            dict(role="user",content=f"Earlier message {number}: "+"words "*25)
            for number in range(30)]))
        self.window.studio_tabs.setCurrentWidget(pane)
        self.window.resize(900,700);self.window.show();self.app.processEvents();pane.show_card()
        bar=pane.history.verticalScrollBar()
        self.assertGreater(bar.maximum(),0)
        bar.setValue(bar.maximum()//3)
        previous=bar.value()
        pane.show_card()
        self.assertEqual(bar.value(),previous)

    def test_chat_streams_into_desktop_without_rebuilding_saved_history(self):
        pane=self.window.chat_studio
        pane.models.addItem("Test GGUF", "test-gguf")
        pane.models.setCurrentIndex(pane.models.count()-1)
        pane.card=pane.service.library.save(dict(pane.card,messages=[
            dict(role="user",content=f"Earlier message {number}: "+"words "*30) for number in range(30)]))
        self.window.studio_tabs.setCurrentWidget(pane);self.window.resize(1500,950);self.window.show();self.app.processEvents()
        pane.show_card();self.app.processEvents()
        if pane.models.findData("test-gguf")<0:pane.models.addItem("Test GGUF","test-gguf")
        pane.models.setCurrentIndex(pane.models.findData("test-gguf"))
        pane.auto_memory.setChecked(False);pane.routing.setChecked(False)
        pane.message.setPlainText("Make a small page")
        started=threading.Event();release=threading.Event()
        def reply(messages,model_id,*args,**kwargs):
            self.assertEqual(model_id,"test-gguf")
            kwargs["on_chunk"]("First")
            started.set()
            if not release.wait(5):raise TimeoutError("Test response was not released")
            kwargs["on_chunk"](" second")
            return dict(text="First second",context={},usage={})
        with patch('ttv.chat.persona_chat.complete',side_effect=reply):
            pane.send()
            self.assertTrue(started.wait(5),pane.status.text())
            self.assertIn("Make a small page",pane.history.toPlainText())
            with patch.object(pane.history,'setHtml',side_effect=AssertionError('Streaming rebuilt the full transcript')):
                pane.poll();self.app.processEvents()
            self.assertEqual(pane.stream_reply.toPlainText(),"First")
            self.assertIn("First",pane.history.toPlainText())
            self.assertIn("Earlier message 0",pane.history.toPlainText())
            self.assertTrue(pane.stream_reply.isHidden())
            self.assertEqual(pane.message.toPlainText(),"")
            bar=pane.history.verticalScrollBar();self.assertEqual(bar.value(),bar.maximum())
            # A reader scrolling up should not get dragged to the live row.
            bar.setValue(bar.maximum()//3);position=bar.value()
            pane.render_stream_reply("First second");self.app.processEvents()
            self.assertEqual(bar.value(),position)
            pane.follow_history_end();self.app.processEvents()
            self.assertEqual(bar.value(),bar.maximum())
            proof=os.environ.get('TTV_UI_FIXTURE_SCREENSHOTS')
            if proof:self.assertTrue(self.window.grab().save(str(Path(proof)/'fixture-inline-stream.png'),'PNG'))
            release.set();self.wait(pane);self.app.processEvents()
        self.assertIn("First second",pane.history.toPlainText())
        self.assertEqual(pane.history.toPlainText().count("First second"),1)
        self.assertTrue(pane.stream_reply.isHidden());self.assertEqual(pane.message.toPlainText(),"")
        self.assertEqual(bar.value(),bar.maximum())
        self.assertEqual(pane.activity.text().strip(),'Idle')
        from PySide6.QtGui import QTextCursor,QTextDocument
        document=pane.history.document();end=QTextCursor(document);end.movePosition(QTextCursor.MoveOperation.End)
        found=document.find("First second",end,QTextDocument.FindFlag.FindBackward)
        self.assertFalse(found.isNull());self.assertTrue(pane.history.cursorRect(found).intersects(pane.history.viewport().rect()))
        if proof:self.assertTrue(self.window.grab().save(str(Path(proof)/'fixture-final-visible.png'),'PNG'))
        self.assertEqual(pane.card["messages"][-1]["model"],"test-gguf")

    def test_failed_chat_restores_user_draft(self):
        pane=self.window.chat_studio
        pane.models.addItem("Test GGUF", "test-gguf")
        pane.models.setCurrentIndex(pane.models.count()-1)
        pane.message.setPlainText("Keep this draft")
        with patch('ttv.chat.persona_chat.complete',side_effect=RuntimeError("Backend failed")):
            pane.send();self.wait(pane)
        self.assertEqual(pane.message.toPlainText(),"Keep this draft")
        self.assertFalse(pane.pending_text)

    def test_bundled_lora_is_visible_as_a_named_choice(self):
        adapter=self.root/"engines/image-studio/lora/Hyper-SD15-4steps-lora.safetensors"
        adapter.parent.mkdir(parents=True);adapter.write_bytes(b"test")
        pane=self.window.image_studio
        pane.refresh_models()
        index=pane.adapter_pick.findData(str(adapter))
        self.assertGreaterEqual(index,0)
        pane.adapter_pick.setCurrentIndex(index)
        self.assertEqual(pane.lora.text(),str(adapter))

    def test_cloned_voice_profile_has_reusable_card_and_reference(self):
        import io,wave
        buffer=io.BytesIO()
        with wave.open(buffer,"wb") as wav:
            wav.setnchannels(1);wav.setsampwidth(2);wav.setframerate(16000);wav.writeframes(b"\x00\x00"*16000)
        asset=self.window.local_studio.upload(buffer.getvalue(),"sample.wav")
        pane=self.window.clone_studio
        pane.received([asset]);pane.profile_name.setText("Test voice");pane.save_profile()
        self.assertGreater(pane.profiles.count(),1)
        pane.reference=None;pane.load_profile()
        self.assertEqual(pane.reference,asset["id"])
        card=json.loads(Path(pane.profiles.currentData()).read_text(encoding="utf-8"))
        self.assertEqual(card["extra"]["asset_id"],asset["id"])
        self.assertEqual(card["cloning"]["method"],"reference conditioning, no retraining")

    def test_generated_persona_opens_a_visible_conversation(self):
        library=self.window.local_studio.library
        with patch('ttv.chat.persona_chat.complete',return_value='{"name":"Gardie","description":"A rooftop gardener"}'):
            card=library.generate("robot gardener","","dolphin-3b",lambda *_:None,lambda:False)
        self.assertTrue(card["first_mes"])
        self.assertEqual(card["mode"],"persona")
        self.assertEqual(card["messages"][0]["content"],card["first_mes"])
        self.assertEqual(card["messages"][0]["model"],"dolphin-3b")

    def test_real_persona_and_user_avatars_are_circular_local_images(self):
        import io
        data=io.BytesIO();Image.new("RGB",(90,70),"teal").save(data,"PNG")
        asset=self.window.local_studio.upload(data.getvalue(),"avatar.png")
        pane=self.window.persona_studio
        pane.card=pane.service.library.save(dict(pane.card,image=asset["id"],user_avatar=asset["id"],messages=[dict(role="user",content="Hello"),dict(role="assistant",content="Welcome back")]))
        pane.show_card()
        preview=pane.service.root/"avatar-previews"/(asset["id"]+".png")
        with Image.open(preview) as image:
            self.assertEqual(image.size,(80,80));self.assertEqual(image.getpixel((0,0))[3],0);self.assertEqual(image.getpixel((40,40))[3],255)
        self.assertIn("avatar-previews",pane.history.toHtml())

    def test_generated_website_assets_keep_linked_filenames(self):
        from ttv.chat.code_artifacts import extract
        files=extract('```html\n<html><link href="theme.css"><script src="app.js"></script></html>\n```\n```css\nbody{color:teal}\n```\n```js\nconsole.log("ready");\n```')
        self.assertEqual(set(files),{"index.html","theme.css","app.js"})
        self.assertEqual(extract('<!doctype html><html>Hi</html>')["index.html"],'<!doctype html><html>Hi</html>')
