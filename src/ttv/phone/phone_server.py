"""Phone access door for TTV: one HTTPS listener, passphrase-gated, loopback only.

Shared by the desktop Web Studio and private phone access. It enforces:

* It binds one address. Today that is 127.0.0.1; the caller passes the mesh address
  when that stage is switched on. It never binds 0.0.0.0.
* Two wrong passphrases and that address is refused for LOCKOUT_SECONDS. The second
  failure is the last attempt, by the operator's own instruction.
* The passphrase is held as a salted scrypt record and compared in constant time; it is
  never written in clear and never logged.
* Every request lands in an append-only JSONL log with the query string stripped, so
  a passphrase sent in a query can never reach disk.
* Tokens are random, expire, live in memory only, and are dropped on restart.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import secrets
from http.cookies import SimpleCookie
from ttv.phone.studio_http import StudioHandlerMixin
import ssl
import subprocess
import threading
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable

ATTEMPTS_ALLOWED = 2          # the second failure is final for that address
LOCKOUT_SECONDS = 15 * 60     # long enough that guessing is pointless
TOKEN_HOURS = 12
ALPHABET = "abcdefghijkmnopqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"

LOGIN_PAGE = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>TTV · locked</title>
<style>
 body{background:#100D17;color:#F1ECFA;font:16px/1.5 "Segoe UI",system-ui,sans-serif;
      margin:0;display:flex;min-height:100vh;align-items:center;justify-content:center;padding:24px}
 .box{width:100%;max-width:340px}
 h1{font-size:18px;margin:0 0 4px} p{color:#A99EB7;font-size:13px;margin:0 0 18px}
 input{width:100%;box-sizing:border-box;background:#1E152C;color:#F1ECFA;border:1px solid #2A1F3D;
       border-radius:12px;padding:14px;font-size:17px;letter-spacing:2px;text-align:center}
 button{width:100%;margin-top:12px;min-height:50px;border:0;border-radius:12px;
        background:linear-gradient(180deg,#7E45CF,#5E2FA0);color:#fff;font-size:16px;font-weight:700}
 .err{color:#E06A6A;font-size:13px;margin-top:10px;min-height:18px}
</style></head><body><div class="box">
<h1>TTV · Text to Various</h1><p>BG Gremlin Group — enter the passphrase to continue.</p>
<input id="p" type="password" autocomplete="current-password" autocapitalize="off" spellcheck="false" inputmode="text" placeholder="passphrase">
<button id="go">Unlock</button>
<p style="margin-top:16px"><a href="/ca.crt" style="color:#B782FF">Install this device's certificate</a><br>
<span style="color:#6B6075;font-size:12px">Downloads the CA. Install it as a CA certificate, then reload — the warning stops.</span></p>
<div class="err" id="e"></div>
</div><script>
const go = async () => {
  const e = document.getElementById("e"); e.textContent = "";
  const r = await fetch("/unlock", {method:"POST", headers:{"Content-Type":"application/json"},
                                    body: JSON.stringify({passphrase: document.getElementById("p").value})});
  if (r.ok) { location.reload(); return; }
  const body = await r.json().catch(() => ({}));
  e.textContent = body.detail || "Refused.";
};
document.getElementById("go").addEventListener("click", go);
document.getElementById("p").addEventListener("keydown", ev => { if (ev.key === "Enter") go(); });
</script></body></html>"""

HOME_PAGE = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>TTV · door open</title>
<style>body{background:#100D17;color:#F1ECFA;font:16px/1.6 "Segoe UI",system-ui,sans-serif;margin:0;
padding:32px;max-width:520px}h1{font-size:19px}code{color:#B782FF}</style></head>
<body><h1>Door open</h1>
<p>Authenticated. Open the Web Studio at this device's root URL.</p>
<p><code>GET /api/health</code> answers only with a valid token.</p></body></html>"""


# The operator's position is that SHA-256 is not to be relied on, so a passphrase is
# stretched with scrypt (memory-hard, salted) rather than hashed once. The stored value
# is "scrypt$n$r$p$<salt>$<digest>"; a plain digest can still be verified so an older
# stored value keeps working.
SCRYPT = dict(n=2 ** 14, r=8, p=1, dklen=32)


def hash_passphrase(text: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.scrypt(text.strip().encode("utf-8"), salt=salt, **SCRYPT)
    return (f"scrypt${SCRYPT['n']}${SCRYPT['r']}${SCRYPT['p']}$"
            f"{salt.hex()}${digest.hex()}")


def verify_passphrase(text: str, stored: str) -> bool:
    """Constant-time check against a scrypt record, or a legacy plain digest."""
    if not stored:
        return False
    if stored.startswith("scrypt$"):
        try:
            _, n, r, p, salt_hex, digest_hex = stored.split("$")
            digest = hashlib.scrypt(text.strip().encode("utf-8"),
                                    salt=bytes.fromhex(salt_hex),
                                    n=int(n), r=int(r), p=int(p), dklen=32)
        except (ValueError, TypeError):
            return False
        return hmac.compare_digest(digest.hex(), digest_hex)
    return hmac.compare_digest(hashlib.sha256(text.strip().encode("utf-8")).hexdigest(), stored)


def new_passphrase(length: int = 9) -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(length))


class AccessLog:
    """Append-only JSONL. Never records prompts, payloads or the passphrase."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    def write(self, **fields: Any) -> None:
        line = json.dumps({"ts": time.strftime("%Y-%m-%d %H:%M:%S"), **fields},
                          ensure_ascii=False)
        with self._lock:
            with self.path.open("a", encoding="utf-8") as handle:
                handle.write(line + "\n")

    def tail(self, count: int = 20) -> list[str]:
        try:
            lines = self.path.read_text(encoding="utf-8").splitlines()
        except OSError:
            return []
        return lines[-count:]


def ensure_certificate(directory: Path, extra: str | None = None) -> tuple[Path, Path]:
    """Issue a per-install certificate for the actual bound address, keeping its CA."""
    import datetime
    import ipaddress
    from cryptography import x509
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ed25519
    from cryptography.x509.oid import NameOID
    directory.mkdir(parents=True, exist_ok=True)
    ca_key, ca_crt = directory / "ca.key", directory / "ca.crt"
    key, crt = directory / "server.key", directory / "server.crt"
    addresses = {"127.0.0.1"}
    if extra: addresses.add(str(ipaddress.ip_address(extra)))
    if crt.is_file() and key.is_file() and ca_crt.is_file():
        try:
            current = x509.load_pem_x509_certificate(crt.read_bytes())
            sans = current.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
            if addresses.issubset({str(a) for a in sans.get_values_for_type(x509.IPAddress)}):
                return crt, key
        except (ValueError, x509.ExtensionNotFound):
            pass
    now = datetime.datetime.now(datetime.timezone.utc)
    if ca_key.is_file() and ca_crt.is_file():
        signing = serialization.load_pem_private_key(ca_key.read_bytes(), password=None)
        ca = x509.load_pem_x509_certificate(ca_crt.read_bytes())
    else:
        signing = ed25519.Ed25519PrivateKey.generate()
        name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "TTV private device CA")])
        ca = (x509.CertificateBuilder().subject_name(name).issuer_name(name)
              .public_key(signing.public_key()).serial_number(x509.random_serial_number())
              .not_valid_before(now-datetime.timedelta(minutes=5)).not_valid_after(now+datetime.timedelta(days=3650))
              .add_extension(x509.BasicConstraints(ca=True,path_length=0),critical=True).sign(signing,algorithm=None))
        ca_key.write_bytes(signing.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
        ca_crt.write_bytes(ca.public_bytes(serialization.Encoding.PEM))
    private=ed25519.Ed25519PrivateKey.generate()
    leaf=(x509.CertificateBuilder().subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,"TTV private studio")]))
          .issuer_name(ca.subject).public_key(private.public_key()).serial_number(x509.random_serial_number())
          .not_valid_before(now-datetime.timedelta(minutes=5)).not_valid_after(now+datetime.timedelta(days=365))
          .add_extension(x509.BasicConstraints(ca=False,path_length=None),critical=True)
          .add_extension(x509.SubjectAlternativeName([x509.DNSName("localhost")]+[x509.IPAddress(ipaddress.ip_address(a)) for a in sorted(addresses)]),critical=False)
          .add_extension(x509.ExtendedKeyUsage([x509.oid.ExtendedKeyUsageOID.SERVER_AUTH]),critical=False)
          .sign(signing,algorithm=None))
    key.write_bytes(private.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
    crt.write_bytes(leaf.public_bytes(serialization.Encoding.PEM))
    return crt,key


class PhoneDoor:
    """The server plus its state: attempts, lockouts, live tokens."""

    def __init__(self, base: Path, digest: str, *, port: int = 8765,
                 bind: str = "127.0.0.1", log_name: str = "phone-access.log",
                 on_unlock: "Callable[[str], dict] | None" = None, tls: bool = True, service=None) -> None:
        self.base = base
        self.digest = digest
        self.port = port
        self.bind = bind
        self.log = AccessLog(base / "logs" / log_name)
        self._fails: dict[str, int] = {}
        self._locked_until: dict[str, float] = {}
        self._tokens: dict[str, float] = {}
        self._lock = threading.Lock()
        self._server: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None
        self.on_unlock = on_unlock
        self.tls = tls
        self.service = service
        self._owns_service = service is None
        self.crt, self.key = ensure_certificate(base / "certs", bind if bind != "127.0.0.1" else None) if tls else (None, None)

    # ---- attempt accounting -------------------------------------------------
    def locked(self, addr: str) -> float:
        until = self._locked_until.get(addr, 0.0)
        return max(0.0, until - time.time())

    def record_failure(self, addr: str) -> bool:
        """Count a wrong passphrase. Returns True when that address is now shut out."""
        with self._lock:
            fails = self._fails.get(addr, 0) + 1
            self._fails[addr] = fails
            if fails >= ATTEMPTS_ALLOWED:
                self._locked_until[addr] = time.time() + LOCKOUT_SECONDS
                return True
            return False

    def clear_failures(self, addr: str) -> None:
        with self._lock:
            self._fails.pop(addr, None)
            self._locked_until.pop(addr, None)

    # ---- tokens -------------------------------------------------------------
    def issue_token(self) -> str:
        token = secrets.token_urlsafe(24)
        with self._lock:
            self._tokens[token] = time.time() + TOKEN_HOURS * 3600
        return token

    def token_valid(self, token: str) -> bool:
        with self._lock:
            expiry = self._tokens.get(token)
            if expiry is None:
                return False
            if expiry < time.time():
                self._tokens.pop(token, None)
                return False
            return True

    def drop_tokens(self) -> None:
        with self._lock:
            self._tokens.clear()

    def authenticated(self, headers) -> bool:
        token = (headers.get("X-TTV-Token") or "").strip()
        if not token:
            cookie = SimpleCookie()
            try: cookie.load(headers.get("Cookie", ""))
            except Exception: return False
            if "TTVSession" in cookie: token = cookie["TTVSession"].value
        return bool(token) and self.token_valid(token)

    # ---- server -------------------------------------------------------------
    def _make_handler(door: "PhoneDoor"):
        class Handler(StudioHandlerMixin, BaseHTTPRequestHandler):
            ttv_door = door
            server_version = "TTV"
            sys_version = ""

            def log_message(self, *_args) -> None:   # our own log instead
                return

            # -- helpers
            def _send(self, status: int, body: bytes, ctype: str = "text/html; charset=utf-8",
                      extra: dict[str, str] | None = None) -> None:
                self.send_response(status)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Referrer-Policy", "no-referrer")
                self.send_header("Content-Security-Policy",
                                 "default-src 'self'; connect-src 'self'; img-src 'self' blob: data:; media-src 'self' blob:; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; frame-src https://perchance.org https://*.perchance.org; frame-ancestors 'none'; base-uri 'none'")
                if status == 200 and self.path == "/unlock" and ctype == "application/json":
                    token = json.loads(body).get("token")
                    if token:
                        secure = "; Secure" if door.tls or self.headers.get("X-Forwarded-Proto") == "https" else ""
                        self.send_header("Set-Cookie", f"TTVSession={token}; HttpOnly; SameSite=Strict; Path=/; Max-Age=43200{secure}")
                for name, value in (extra or {}).items():
                    self.send_header(name, value)
                self.end_headers()
                self.wfile.write(body)

            def _json(self, status: int, payload: dict[str, Any]) -> None:
                self._send(status, json.dumps(payload).encode("utf-8"), "application/json")

            def _log(self, status: int, **extra: Any) -> None:
                path = (self.path or "/").split("?", 1)[0]
                door.log.write(addr=self.client_address[0], method=self.command, path=path,
                               status=status, agent=(self.headers.get("User-Agent") or "")[:80],
                               **extra)

            def _body(self) -> dict[str, Any]:
                try:
                    length = int(self.headers.get("Content-Length") or 0)
                except ValueError:
                    return {}
                if length <= 0 or length > 1048576:
                    return {}
                try:
                    return json.loads(self.rfile.read(length).decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError):
                    return {}

            # -- routes
            def _legacy_GET(self) -> None:
                path = (self.path or "/").split("?", 1)[0]
                addr = self.client_address[0]
                if door.locked(addr) > 0:
                    self._log(HTTPStatus.TOO_MANY_REQUESTS, reason="locked")
                    self._json(429, {"detail": "Locked after two wrong passphrases.",
                                     "retry_in": int(door.locked(addr))})
                    return
                if path == "/api/health":
                    if not door.authenticated(self.headers):
                        self._log(HTTPStatus.UNAUTHORIZED)
                        self._json(401, {"detail": "Passphrase required."})
                        return
                    import shutil
                    usage = shutil.disk_usage(door.base)
                    self._log(HTTPStatus.OK)
                    self._json(200, {"ok": True, "port": door.port, "bind": door.bind,
                                     "free_gib": round(usage.free / 2**30, 2)})
                    return
                if path == "/ca.crt":
                    # Public key material: no secret here, and the phone needs it
                    # before it can trust anything else this server says.
                    try:
                        body = (door.base / "certs" / "ca.crt").read_bytes()
                    except OSError:
                        self._log(HTTPStatus.NOT_FOUND)
                        self._json(404, {"detail": "No certificate yet."})
                        return
                    self._log(HTTPStatus.OK, action="ca")
                    self._send(200, body, "application/x-x509-ca-cert")
                    return
                if path in ("/", "/index.html"):
                    if door.authenticated(self.headers):
                        self._log(HTTPStatus.OK)
                        self._send(200, HOME_PAGE.encode("utf-8"))
                    else:
                        self._log(HTTPStatus.UNAUTHORIZED)
                        self._send(401, LOGIN_PAGE.encode("utf-8"))
                    return
                self._log(HTTPStatus.NOT_FOUND)
                self._json(404, {"detail": "Not found."})

            def _legacy_POST(self) -> None:
                path = (self.path or "/").split("?", 1)[0]
                addr = self.client_address[0]
                if path not in ("/unlock", "/lock"):
                    self._log(HTTPStatus.NOT_FOUND)
                    self._json(404, {"detail": "Not found."})
                    return
                if door.locked(addr) > 0:
                    self._log(HTTPStatus.TOO_MANY_REQUESTS, reason="locked")
                    self._json(429, {"detail": "Locked after two wrong passphrases.",
                                     "retry_in": int(door.locked(addr))})
                    return
                if path == "/lock":
                    door.drop_tokens()
                    self._log(HTTPStatus.OK, action="lock")
                    self._json(200, {"ok": True})
                    return
                offered = str(self._body().get("passphrase", ""))
                if verify_passphrase(offered, door.digest):
                    door.clear_failures(addr)
                    token = door.issue_token()
                    self._log(HTTPStatus.OK, action="unlock")
                    payload = {"token": token, "expires_hours": TOKEN_HOURS}
                    if door.on_unlock is not None:
                        # The unlock is what reveals the SSH door, and only for this
                        # address; whatever it reports is handed back to the phone.
                        try:
                            payload["ssh"] = door.on_unlock(addr)
                        except Exception as error:      # noqa: BLE001 - reported
                            payload["ssh"] = {"opened": False,
                                              "detail": f"{type(error).__name__}: {error}"}
                    self._json(200, payload)
                    return
                locked_now = door.record_failure(addr)
                self._log(
                    HTTPStatus.TOO_MANY_REQUESTS if locked_now else HTTPStatus.UNAUTHORIZED,
                    action="refused", locked=locked_now)
                if locked_now:
                    self._json(429, {"detail": "Wrong. That was the second attempt — "
                                               "this address is now locked.",
                                     "retry_in": LOCKOUT_SECONDS})
                else:
                    self._json(401, {"detail": "Wrong passphrase. One attempt left."})

        return Handler

    def start(self) -> str:
        import ipaddress
        address = ipaddress.ip_address(self.bind)
        if address.is_unspecified or (not self.tls and not address.is_loopback):
            raise ValueError("Plain HTTP is permitted only on loopback; remote access requires HTTPS")
        from ttv.core.studio_service import StudioService
        if self.service is None:
            self.service = StudioService(self.base / "studio")
        handler = self._make_handler()
        server = ThreadingHTTPServer((self.bind, self.port), handler)
        # A port of 0 asks the OS for a free one; report the one we actually hold.
        self.port = server.server_address[1]
        server.daemon_threads = True
        if self.tls:
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            context.minimum_version = ssl.TLSVersion.TLSv1_2
            context.load_cert_chain(certfile=str(self.crt), keyfile=str(self.key))
            server.socket = context.wrap_socket(server.socket, server_side=True)
        self._server = server
        self._thread = threading.Thread(target=server.serve_forever, daemon=True,
                                        name="ttv-phone-door")
        self._thread.start()
        self.log.write(addr="-", method="-", path="-", status=0, event="listening",
                       bind=self.bind, port=self.port)
        return f"{'https' if self.tls else 'http'}://{self.bind}:{self.port}"

    def stop(self) -> None:
        if self.service is not None and self._owns_service:
            self.service.close()
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
            self._server = None
        self.drop_tokens()
        self.log.write(addr="-", method="-", path="-", status=0, event="stopped")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="TTV phone door (stage 2a)")
    parser.add_argument("--base", default=str(Path.home() / "AppData/Local/BGGremlinGroup/TTV/phone"))
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--bind", default="127.0.0.1")
    parser.add_argument("--passphrase", help="for a one-off test; otherwise one is generated")
    args = parser.parse_args()

    base = Path(args.base)
    phrase = args.passphrase or new_passphrase()
    door = PhoneDoor(base, hash_passphrase(phrase), port=args.port, bind=args.bind)
    url = door.start()
    print(f"listening on {url}")
    if not args.passphrase:
        print(f"passphrase: {phrase}")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        door.stop()
