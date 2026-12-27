"""Actual-model AgentPane submission inside the frozen application."""
import json
from pathlib import Path
import sys
import time
import traceback


def verify(destination, model):
    from PySide6.QtWidgets import QApplication,QWidget
    from studio_service import StudioService
    from agent_panel import AgentPane
    destination=Path(destination);destination.mkdir(parents=True,exist_ok=True)
    report=dict(ok=False,model=model,frozen=bool(getattr(sys,'frozen',False)),
                method='Native AgentPane submission; no mouse-driven acceptance claimed')
    app=QApplication.instance() or QApplication([])
    owner=QWidget();owner.local_studio=StudioService(destination/'studio-state')
    pane=AgentPane(owner);started=time.monotonic()
    try:
        assert not pane.read.isChecked() and not pane.write.isChecked()
        workspace=destination/'workspace';workspace.mkdir(exist_ok=True)
        pane.workspace.setText(str(workspace));index=pane.models.findData(model)
        if index<0:raise ValueError('Selected model is not installed')
        pane.models.setCurrentIndex(index);pane.mode.setCurrentIndex(pane.mode.findData('task'))
        pane.read.setChecked(True);pane.write.setChecked(True)
        pane.task_text.setPlainText('Use write_file once to create hello.txt containing exactly AGENT_FROZEN_OK. Then return a final answer.')
        pane.expected_path.setText('hello.txt');pane.expected_text.setText('AGENT_FROZEN_OK');pane.run_agent()
        while pane.active and time.monotonic()-started<900:
            app.processEvents();time.sleep(.05)
        if pane.active:
            pane.cancel();raise TimeoutError('Native agent task timed out')
        result=json.loads(pane.result.toPlainText())
        target=workspace/'hello.txt'
        assert target.read_text(encoding='utf-8')=='AGENT_FROZEN_OK'
        assert result['verified'] and pane.broker.revoked
        report.update(ok=True,seconds=round(time.monotonic()-started,1),output_bytes=target.stat().st_size,
                      tool_events=sum(e['kind']=='tool' for e in result['events']),permissions_revoked=True)
    except Exception:report['error']=traceback.format_exc()
    finally:
        if pane.task:
            pane.cancel();pane.task.wait(30000)
        owner.local_studio.close();pane.close();owner.close()
        (destination/'agent-verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return 0 if report['ok'] else 1
