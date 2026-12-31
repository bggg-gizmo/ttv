"""Actual owned Chromium navigate/read/fill/click plus independent permission checks."""
import argparse,json,sys,threading
sys.stdout.reconfigure(encoding='utf-8',errors='replace')
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent));sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from ttv.agents.browser_backend import install
from ttv.agents.local_agents import WorkspaceBroker
parser=argparse.ArgumentParser();parser.add_argument('destination',type=Path);args=parser.parse_args();args.destination.mkdir(parents=True,exist_ok=True)
install(lambda f,m:print(m,flush=True))
page=b'<html><body><h1>TTV browser fixture</h1><input id="query"><button id="apply" onclick="document.getElementById(\'result\').textContent=document.getElementById(\'query\').value">Apply</button><p id="result"></p></body></html>'
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):self.send_response(200);self.send_header('Content-Type','text/html');self.end_headers();self.wfile.write(page)
    def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start()
broker=WorkspaceBroker(args.destination,['browser'],browser_root=args.destination/'temporary-profiles');pid=None
try:
    prefix='mcp__harnessman_browser__'
    broker.call(prefix+'navigate',{'url':f'http://127.0.0.1:{server.server_port}'},mode='task');pid=broker.browser.process.pid
    broker.call(prefix+'fill',{'selector':'#query','text':'TTV_REAL_BROWSER_OK'},mode='task')
    broker.call(prefix+'click',{'selector':'#apply'},mode='task')
    result=broker.call(prefix+'read',{},mode='task');assert 'TTV_REAL_BROWSER_OK' in result
    broker.revoke()
    try:broker.call(prefix+'read',{},mode='yolo');raise AssertionError('Revoked browser grant was accepted')
    except PermissionError:pass
    report=dict(ok=True,method='Actual portable Chromium process controlled through adapted Harnessman hands and TTV permission broker',navigate_fill_click_read_verified=True,grant_revocation_verified=True,existing_personal_profile_used=False,local_fixture=True,model_inference_run=False)
    (args.destination/'browser-verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report),flush=True)
finally:broker.revoke();server.shutdown();server.server_close()
