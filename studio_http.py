"""Authenticated studio routes mounted on the existing phone-access server."""
import json
import mimetypes
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit


class StudioHandlerMixin:
    def _same_origin(self):
        origin=self.headers.get("Origin")
        return not origin or urlsplit(origin).netloc==self.headers.get("Host","")

    def _require_auth(self):
        if not self.ttv_door.authenticated(self.headers):
            self._json(401,{"detail":"Unlock this studio first"})
            return False
        return True

    def do_GET(self):
        path=urlsplit(self.path).path
        door=self.ttv_door
        if path=="/api/health" or path=="/ca.crt":
            return self._legacy_GET()
        if path in ("/","/index.html") and not door.authenticated(self.headers):
            return self._legacy_GET()
        if not self._require_auth():return
        try:
            if path in ("/","/index.html","/studio.js","/studio.css"):
                filename="index.html" if path in ("/","/index.html") else path[1:]
                root=Path(getattr(sys,"_MEIPASS",Path(__file__).resolve().parent))/"webstudio"
                data=(root/filename).read_bytes()
                self._send(200,data,mimetypes.guess_type(filename)[0] or "application/octet-stream")
            elif path=="/api/catalogue":self._json(200,door.service.catalogue())
            elif path=="/api/gallery":self._json(200,{"assets":door.service.gallery()})
            elif path=="/api/templates":
                self._json(200,{"templates":door.service.templates()})
            elif path=="/api/personas":self._json(200,{"personas":door.service.library.list()})
            elif path=="/api/jobs":
                with door.service.lock:self._json(200,{"jobs":[dict(j) for j in door.service.jobs.values()]})
            elif path.startswith("/api/jobs/"):self._json(200,door.service.job(path.rsplit("/",1)[1]))
            elif path.startswith("/api/files/"):
                self._file(door.service.resolve(path.rsplit("/",1)[1]))
            else:self._json(404,{"detail":"Not found"})
        except (OSError,ValueError,KeyError) as error:self._json(400,{"detail":str(error)})

    def _file(self,path):
        total=path.stat().st_size;start=0;end=total-1
        offered=self.headers.get("Range","")
        if offered:
            match=re.fullmatch(r"bytes=(\d+)-(\d*)",offered)
            if not match:
                self._send(416,b"Invalid byte range","text/plain");return
            start=int(match[1]);end=min(end,int(match[2])) if match[2] else end
            if start>end or start>=total:
                self._send(416,b"Invalid byte range","text/plain");return
        self.send_response(206 if offered else 200)
        self.send_header("Content-Type",mimetypes.guess_type(path.name)[0] or "application/octet-stream")
        self.send_header("Content-Length",str(end-start+1))
        self.send_header("Accept-Ranges","bytes")
        self.send_header("Cache-Control","private, no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        if offered:self.send_header("Content-Range",f"bytes {start}-{end}/{total}")
        self.end_headers()
        with path.open("rb") as source:
            source.seek(start);remaining=end-start+1
            while remaining:
                block=source.read(min(65536,remaining))
                if not block:break
                self.wfile.write(block);remaining-=len(block)

    def do_POST(self):
        if not self._same_origin():
            self._json(403,{"detail":"Cross-site requests are refused"});return
        path=urlsplit(self.path).path
        if path=="/unlock":return self._legacy_POST()
        if not self._require_auth():return
        if path=="/lock":return self._legacy_POST()
        try:
            if path=="/api/upload":
                length=int(self.headers.get("Content-Length",0))
                if not 0<length<=128*1024*1024:raise ValueError("Upload limit: 128 MiB")
                data=self.rfile.read(length)
                result=self.ttv_door.service.upload(data,unquote(self.headers.get("X-Filename","upload.png")))
                self._json(200,result)
            elif path=="/api/jobs":self._json(202,self.ttv_door.service.submit(self._body()))
            elif path=="/api/template":
                self._json(200,self.ttv_door.service.template(self._body()["id"]))
            elif path.startswith("/api/jobs/") and path.endswith("/cancel"):
                self.ttv_door.service.cancel(path.split("/")[-2]);self._json(200,{"ok":True})
            elif path=="/api/personas/save":self._json(200,self.ttv_door.service.library.save(self._body()))
            elif path=="/api/personas/reset":
                card=self.ttv_door.service.library.get(self._body()["id"]);card["messages"]=[]
                target=self.ttv_door.service.library._path(card["id"])
                with self.ttv_door.service.library.lock:target.write_text(json.dumps(card),encoding="utf-8")
                self._json(200,card)
            else:self._json(404,{"detail":"Not found"})
        except (OSError,ValueError,KeyError,TypeError) as error:self._json(400,{"detail":str(error)})
