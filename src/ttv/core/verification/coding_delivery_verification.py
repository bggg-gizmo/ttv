"""Actual native selected-model file delivery and typed continuation workflow."""
import ast,json,os,sys,time,traceback
from pathlib import Path

def verify(destination,model='coder-3b'):
    destination=Path(destination);destination.mkdir(parents=True,exist_ok=True)
    os.environ.update(APPDATA=str(destination/'settings'),LOCALAPPDATA=str(destination/'local'),QT_QPA_PLATFORM='offscreen')
    from PySide6.QtWidgets import QApplication,QWidget
    from ttv.ui.native_studios import ChatPane
    from ttv.core.studio_service import StudioService
    from ttv.voice.ttv_core import save_settings
    from pypdf import PdfReader
    app=QApplication.instance() or QApplication([]);owner=QWidget();owner.local_studio=StudioService(destination/'studio')
    pane=None;report=dict(ok=False,frozen=bool(getattr(sys,'frozen',False)),model=model,method='Actual native ChatPane selected-model multi-file delivery, PDF delivery and ordinary typed continuation',checks=[])
    try:
        save_settings({'output_root':str(destination/'outputs')});pane=ChatPane(owner)
        index=pane.models.findData(model)
        if index<0:raise ValueError('Requested model is not installed')
        def send(text,tokens):
            pane.models.setCurrentIndex(index);pane.reply.setValue(tokens);pane.context.setValue(4096);pane.temperature.setValue(.1)
            pane.message.setPlainText(text);pane.send();started=time.monotonic()
            while pane.active and time.monotonic()-started<900:app.processEvents();time.sleep(.05)
            if pane.active:pane.cancel();raise TimeoutError('Coding workflow did not finish')
            card=owner.local_studio.library.get(pane.card['id']);answer=card['messages'][-1]
            if answer.get('role')!='assistant' or answer.get('model')!=model:raise AssertionError('Exact selected model did not return a reply')
            return card,answer
        _,answer=send('Create add.py defining add(a, b) to return a + b, and settings.json containing {"operation":"addition"}. Return both complete files in filename-labeled code fences. No other files.',512)
        delivery=answer.get('artifact_delivery',{});assert delivery.get('status')=='saved',delivery
        files={f['name']:Path(f['path']) for f in delivery['files']}
        assert all(n in files for n in ('add.py','add.py.txt','settings.json','settings.json.txt'))
        parsed=ast.parse(files['add.py'].read_text());assert any(isinstance(n,ast.FunctionDef) and n.name=='add' for n in parsed.body)
        assert json.loads(files['settings.json'].read_text())['operation']=='addition'
        assert files['add.py'].read_bytes()==files['add.py.txt'].read_bytes()
        report['checks'].append('Actual selected-model Python + JSON project automatically saved with exact TXT companions; Python parsed and JSON independently checked')
        _,answer=send('Create guide.pdf explaining in three short sentences what a unit test is. Plain document text only.',160)
        delivery=answer.get('artifact_delivery',{});assert delivery.get('status')=='saved',delivery
        pdf=next(Path(f['path']) for f in delivery['files'] if f['name']=='guide.pdf')
        assert pdf.read_bytes().startswith(b'%PDF-') and 'test' in ''.join(p.extract_text() or '' for p in PdfReader(pdf).pages).lower()
        report['checks'].append('Requested PDF automatically saved from actual model text; binary PDF independently reopened and readable text extracted')
        pane.new();card,answer=send('Create arithmetic.py defining add(a,b), subtract(a,b), multiply(a,b) and divide(a,b). Each returns its arithmetic result; divide raises ValueError for zero b. Include a one-sentence docstring per function. Return the complete Python file in one filename-labeled fenced block.',32)
        before=answer['content'];before_count=len(card['messages'])
        card,answer=send('continue',768)
        assert answer['content'].startswith(before) and len(answer['content'])>len(before)
        assert len(card['messages'])==before_count and answer.get('continuation_count')==1
        delivery=answer.get('artifact_delivery',{});assert delivery.get('status')=='saved',delivery
        source=next(Path(f['path']) for f in delivery['files'] if f['name']=='arithmetic.py')
        parsed=ast.parse(source.read_text());assert {'add','subtract','multiply','divide'}<={n.name for n in parsed.body if isinstance(n,ast.FunctionDef)}
        report['checks'].append('Ordinary typed continue retained original partial answer, appended real model suffix without a new turn, and automatically delivered complete parseable Python')
        report.update(ok=True,performance=card.get('performance',{}),quality_acceptance_claimed=False)
    except Exception:report['error']=traceback.format_exc()
    finally:
        if pane:
            if pane.active:pane.cancel()
            pane.timer.stop();pane.draft_timer.stop();pane.close()
        owner.local_studio.close();owner.close()
        (destination/'coding-delivery-verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return 0 if report['ok'] else 1

if __name__=='__main__':raise SystemExit(verify(Path(sys.argv[1]),sys.argv[2] if len(sys.argv)>2 else 'coder-3b'))
