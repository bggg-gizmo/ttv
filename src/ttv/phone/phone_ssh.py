"""Short-lived SSH door for TTV: it only exists when asked for, and only forwards.

Design rules this enforces:

* The listener is not running at rest. It is created when a passphrase has been
  accepted, and torn down after TTL_SECONDS regardless of what happens next.
* It binds one address - the mesh address the operator pinned - never 0.0.0.0.
* A successful login cannot run anything. Sessions (shell, exec, subsystem) are
  refused. The only thing permitted is a TCP forward to exactly one destination on
  the loopback interface, so a stolen key buys a doorway to the web server and
  nothing else.
* Public key only, Ed25519 only. Algorithm lists are pinned by name so an old client
  offering RSA or SHA-1 cannot negotiate down.
* Every connection attempt is logged with the fingerprint offered, so the operator's
  audit shows refused keys as well as accepted ones.
* A Windows Firewall rule is added for the single client address and removed when the
  listener closes. If that fails for want of administrator rights, it says so instead
  of pretending the door is open.
"""
from __future__ import annotations

import asyncio
import json
import os
import subprocess
import threading
import time
from pathlib import Path
from typing import Any

import asyncssh

TTL_SECONDS = 60
MAX_CONNECTIONS = 2
HOST_KEY_NAME = "ssh_host_ed25519_key"
FIREWALL_RULE = "TTV phone SSH (temporary)"

# Pinned by name. Anything not listed is refused rather than negotiated.
# Post-quantum hybrid first (ML-KEM-768, then sntrup761), Curve25519 last. Every one
# of these is a modern authenticated exchange; nothing here is RSA or SHA-1.
KEX_ALGS = ["mlkem768x25519-sha256",
            "curve25519-sha256",
            "curve25519-sha256@libssh.org"]
ENCRYPTION_ALGS = ["chacha20-poly1305@openssh.com", "aes256-gcm@openssh.com"]
MAC_ALGS = ["hmac-sha2-512-etm@openssh.com", "hmac-sha2-256-etm@openssh.com"]


def host_key(base: Path) -> asyncssh.SSHKey:
    """Load the server's Ed25519 host key, creating it once."""
    path = base / "certs" / HOST_KEY_NAME
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        return asyncssh.read_private_key(str(path))
    key = asyncssh.generate_private_key("ssh-ed25519")
    path.write_bytes(key.export_private_key())
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return key


class SshLog:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    def write(self, **fields: Any) -> None:
        line = json.dumps({"ts": time.strftime("%Y-%m-%d %H:%M:%S"), **fields}, ensure_ascii=False)
        with self._lock:
            with self.path.open("a", encoding="utf-8") as handle:
                handle.write(line + "\n")


def add_firewall_rule(port: int, client_ip: str) -> tuple[bool, str]:
    """Permit exactly one address to reach the SSH port, and nothing else."""
    command = ["netsh", "advfirewall", "firewall", "add", "rule",
               f"name={FIREWALL_RULE}", "dir=in", "action=allow",
               "protocol=TCP", f"localport={port}", f"remoteip={client_ip}"]
    result = subprocess.run(command, capture_output=True, text=True)
    ok = result.returncode == 0
    return ok, (result.stdout or result.stderr).strip()[:300]


def remove_firewall_rule() -> None:
    subprocess.run(["netsh", "advfirewall", "firewall", "delete", "rule",
                    f"name={FIREWALL_RULE}"], capture_output=True, text=True)


class _Server(asyncssh.SSHServer):
    """Refuses everything except a forward to one loopback destination."""

    def __init__(self, door: "SshDoor", log: SshLog) -> None:
        self.door = door
        self.log = log
        self.peer = "?"
        self.fingerprint = "?"

    def connection_made(self, conn) -> None:
        self.peer = conn.get_extra_info("peername")[0] if conn.get_extra_info("peername") else "?"

    def begin_auth(self, username: str) -> bool:
        # Always require a key; there is no password or keyboard-interactive path.
        return True

    def public_key_auth_supported(self) -> bool:
        return True

    def password_auth_supported(self) -> bool:
        return False

    def kbdint_auth_supported(self) -> bool:
        return False

    def validate_public_key(self, username: str, key) -> bool:
        self.fingerprint = key.get_fingerprint()
        allowed = self.door.allowed_fingerprints
        ok = self.fingerprint in allowed and username == self.door.username
        self.log.write(event="key", addr=self.peer, user=username,
                       fingerprint=self.fingerprint, accepted=ok)
        return ok

    def session_requested(self) -> bool:
        # No shell, no exec, no subsystems, ever.
        self.log.write(event="session-refused", addr=self.peer, fingerprint=self.fingerprint)
        return False

    def connection_requested(self, dest_host: str, dest_port: int,
                             orig_host: str, orig_port: int):
        wanted_host, wanted_port = self.door.forward_target
        allowed = dest_port == wanted_port and dest_host in (wanted_host, "localhost")
        self.log.write(event="forward", addr=self.peer, fingerprint=self.fingerprint,
                       wanted=f"{dest_host}:{dest_port}", allowed=allowed)
        if allowed:
            return True
        return False

    def connection_lost(self, exc) -> None:
        self.door._release()


class SshDoor:
    """Creates the listener on demand and destroys it when the window closes."""

    def __init__(self, base: Path, *, bind: str, port: int = 2222,
                 forward_target: tuple[str, int] = ("127.0.0.1", 8765),
                 authorized_keys: Path | None = None, username: str = "ttv",
                 ttl: int = TTL_SECONDS, max_connections: int = MAX_CONNECTIONS) -> None:
        self.base = base
        self.bind = bind
        self.port = port
        self.forward_target = forward_target
        self.username = username
        self.ttl = ttl
        self.max_connections = max_connections
        self.key_path = authorized_keys or (base / "authorized_keys")
        self.log = SshLog(base / "logs" / "phone-ssh.log")
        self.host_key = host_key(base)
        self.allowed_fingerprints: set[str] = set()
        self._load_authorized()

        self._loop: asyncio.AbstractEventLoop | None = None
        self._thread: threading.Thread | None = None
        self._server: asyncssh.SSHAcceptor | None = None
        self._timer: threading.Timer | None = None
        self._active = 0
        self._guard = threading.Lock()
        self.opened_at: float = 0.0
        self.closed_at: float = 0.0
        self.firewall: tuple[bool, str] = (False, "not attempted")

    # ---- authorised keys ----------------------------------------------------
    def _load_authorized(self) -> None:
        self.allowed_fingerprints = set()
        try:
            text = self.key_path.read_text(encoding="utf-8")
        except OSError:
            return
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            try:
                self.allowed_fingerprints.add(asyncssh.import_public_key(line).get_fingerprint())
            except (ValueError, asyncssh.KeyImportError):
                continue

    def add_authorized_key(self, public_key_text: str) -> str:
        key = asyncssh.import_public_key(public_key_text)
        self.key_path.parent.mkdir(parents=True, exist_ok=True)
        with self.key_path.open("a", encoding="utf-8") as handle:
            handle.write(public_key_text.strip() + "\n")
        self._load_authorized()
        return key.get_fingerprint()

    def host_fingerprint(self) -> str:
        return self.host_key.get_fingerprint()

    # ---- lifecycle ----------------------------------------------------------
    def open(self, client_ip: str = "") -> dict[str, Any]:
        if self._thread is not None:
            return {"opened": False, "detail": "already open", "expires_in": self.remaining()}
        if not self.allowed_fingerprints:
            return {"opened": False, "detail": "no authorised key yet; pair the phone first"}

        ready = threading.Event()
        failure: dict[str, Any] = {}

        def runner() -> None:
            loop = asyncio.new_event_loop()
            self._loop = loop
            asyncio.set_event_loop(loop)
            try:
                server = loop.run_until_complete(self._create())
                self._server = server
                self.opened_at = time.time()
                ready.set()
                loop.run_forever()
            except Exception as error:                     # noqa: BLE001 - reported
                failure["detail"] = f"{type(error).__name__}: {error}"
                ready.set()
            finally:
                try:
                    loop.close()
                except Exception:
                    pass

        self._thread = threading.Thread(target=runner, name="ttv-ssh-door", daemon=True)
        self._thread.start()
        ready.wait(timeout=15)
        if failure:
            self._thread = None
            self.log.write(event="open-failed", detail=failure["detail"])
            return {"opened": False, "detail": failure["detail"]}

        ok, message = add_firewall_rule(self.port, client_ip) if client_ip else (False, "no client address")
        self.firewall = (ok, message)
        self.log.write(event="opened", bind=self.bind, port=self.port,
                       ttl=self.ttl, client=client_ip or "-", firewall=ok)

        self._timer = threading.Timer(self.ttl, self.close, kwargs={"reason": "window closed"})
        self._timer.daemon = True
        self._timer.start()
        return {"opened": True, "bind": self.bind, "port": self.port,
                "expires_in": self.ttl, "firewall": ok, "firewall_detail": message,
                "host_fingerprint": self.host_fingerprint()}

    async def _create(self):
        return await asyncssh.listen(
            host=self.bind, port=self.port,
            server_host_keys=[self.host_key],
            server_factory=lambda: _Server(self, self.log),
            kex_algs=KEX_ALGS, encryption_algs=ENCRYPTION_ALGS, mac_algs=MAC_ALGS,
            reuse_address=True,
        )

    def remaining(self) -> int:
        if not self.opened_at or self._thread is None:
            return 0
        return max(0, int(self.opened_at + self.ttl - time.time()))

    def _release(self) -> None:
        with self._guard:
            self._active = max(0, self._active - 1)

    def close(self, reason: str = "closed") -> None:
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None
        if self._server is not None and self._loop is not None:
            loop = self._loop
            server = self._server
            self._server = None

            async def shutdown() -> None:
                server.close()
                try:
                    await server.wait_closed()
                finally:
                    # Cancel anything still pending (accept loops) before the loop ends,
                    # otherwise asyncio complains that a task outlived its loop.
                    for task in asyncio.all_tasks():
                        task.cancel()
                    await asyncio.sleep(0)

            try:
                future = asyncio.run_coroutine_threadsafe(shutdown(), loop)
                future.result(timeout=5)
            except Exception:
                pass
            try:
                loop.call_soon_threadsafe(loop.stop)
            except Exception:
                pass
            thread = self._thread
            if thread is not None:
                thread.join(timeout=5)
        self._thread = None
        self.closed_at = time.time()
        remove_firewall_rule()
        self.log.write(event="closed", reason=reason,
                       lived=round(self.closed_at - (self.opened_at or self.closed_at), 1))
        self.opened_at = 0.0
