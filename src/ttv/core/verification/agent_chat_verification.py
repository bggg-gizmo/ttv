"""Changed-path native chat/agent checks; no image/audio inference or model claims."""
import json
import os
from pathlib import Path
import sys
import traceback


def verify(destination):
    destination=Path(destination);destination.mkdir(parents=True,exist_ok=True)
    os.environ.update(APPDATA=str(destination/'settings'),LOCALAPPDATA=str(destination/'local'),QT_QPA_PLATFORM='offscreen')
    report=dict(ok=False,frozen=bool(getattr(sys,'frozen',False)),inference_run=False,checks=[])
    owner=None
    try:
        from PySide6.QtWidgets import QApplication,QWidget
        from ttv.core.studio_service import StudioService
        from ttv.agents.agent_panel import AgentPane
        from ttv.ui.native_studios import ChatPane
        from ttv.chat.code_artifacts import extract,save_files,save_document
        from ttv.chat.document_context import read_document
        from ttv.agents.local_agents import WorkspaceBroker
        from ttv.chat.local_knowledge import KnowledgeStore
        from pypdf import PdfReader
        app=QApplication.instance() or QApplication([])
        owner=QWidget();owner.local_studio=StudioService(destination/'studio-state')
        agent=AgentPane(owner);chat=ChatPane(owner)
        assert all(not field.isChecked() for field in (agent.read,agent.write,agent.edit,agent.execute))
        assert agent.pause_button and agent.task_update and chat.attachment_status
        report['checks'].append('Native agent controls and chat attachment status load; all grants start OFF')
        workspace=destination/'workspace';workspace.mkdir(exist_ok=True)
        broker=WorkspaceBroker(workspace,['execute','read'])
        cmd=str(Path(os.environ.get('SystemRoot','C:/Windows'))/'System32/cmd.exe')
        result=json.loads(broker.call('run_command',dict(argv=[cmd,'/d','/c','echo NATIVE_COMMAND_OK>command.txt']),mode='task'))
        assert result['exit_code']==0 and (workspace/'command.txt').read_text().strip()=='NATIVE_COMMAND_OK'
        broker.revoke();assert broker.revoked
        report['checks'].append('Command broker owns and runs a real Windows command; actual file verified; grant revoked')
        pdf=workspace/'reply.pdf';save_document(pdf,'Native PDF export with actual readable text.')
        assert 'readable' in ''.join(page.extract_text() or '' for page in PdfReader(pdf).pages)
        assert pdf.with_name('reply.pdf.txt').exists()
        chat.attachment=pdf;chat.attachment_ready(dict(content=read_document(pdf)))
        assert 'readable' in chat.attachment_text and 'Ready for selected model' in chat.attachment_status.text()
        original=chat.card['id'];chat.message.setPlainText('Recover my draft');chat.persist_draft()
        chat.new();chat.saved.setCurrentIndex(chat.saved.findData(original))
        assert chat.message.toPlainText()=='Recover my draft' and 'readable' in chat.attachment_text
        report['checks'].append('Native per-conversation draft and extracted attachment recover without automatic submission')
        save_files(workspace,extract('```rust\nfn main() {}\n```\n```gdscript\nextends Node\n```'))
        assert (workspace/'main.rs.txt').read_text()==(workspace/'main.rs').read_text()
        report['checks'].append('Valid PDF plus text partner, code-format pairs and actual attachment extraction work in this runtime')
        store=KnowledgeStore(owner.local_studio.root/'knowledge')
        store.save(dict(name='Verification procedure',kind='skill',content='Inspect actual command exit codes.'))
        assert store.context('Use Verification procedure')[1]
        report['checks'].append('Shared persistent local skill store is installed and retrieves relevant saved instructions')
        agent.timer.stop();chat.timer.stop();agent.close();chat.close()
        report['ok']=True
    except Exception:report['error']=traceback.format_exc()
    finally:
        if owner:owner.local_studio.close();owner.close()
        (destination/'agent-chat-ui-verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return 0 if report['ok'] else 1
