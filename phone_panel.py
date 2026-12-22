"""Phone access: one controller owns the lifecycle, a panel configures it.

Rules this implements, taken from the operator's instructions:

* **Off at launch.** The controller is created with the window and opens nothing until
  the sidebar toggle is used. No listener exists after TTV starts.
* **Closing TTV stops it.** The main window calls stop() on close, so nothing is left
  listening behind a closed app.
* Closing the settings dialog does not stop the door - only the toggle or the app
  closing does - so it can be configured and left running.
* The web door binds the mesh address: that is the surface meant to be reachable, and
  it is a padlocked HTTPS page. The SSH listener exists only for sixty seconds after a
  passphrase is accepted, and only for the address that authenticated.
* The passphrase is stretched with scrypt, never hashed with SHA-256, never in clear.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (QDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
                               QMessageBox, QPlainTextEdit, QPushButton, QSpinBox,
                               QVBoxLayout)

from phone_server import PhoneDoor, hash_passphrase, new_passphrase
from phone_ssh import SshDoor, host_key

MESH_RANGE = re.compile(r"^100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.")


def phone_root() -> Path:
    base = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "BGGremlinGroup" / "TTV" / "phone"
    base.mkdir(parents=True, exist_ok=True)
    return base


def detect_mesh_address() -> str:
    """Nord Meshnet hands out an address in 100.64.0.0/10. Empty when not connected."""
    try:
        result = subprocess.run(["powershell", "-NoProfile", "-Command",
                                 "Get-NetIPAddress -AddressFamily IPv4 | "
                                 "Select-Object -ExpandProperty IPAddress"],
                                capture_output=True, text=True, timeout=15)
    except (OSError, subprocess.SubprocessError):
        return ""
    for line in (result.stdout or "").splitlines():
        address = line.strip()
        if MESH_RANGE.match(address):
            return address
    return ""


class PhoneAccessController:
    """Owns the door and the SSH window. Silent until asked to start."""

    def __init__(self, root: Path | None = None) -> None:
        self.root = root or phone_root()
        self.settings_path = self.root / "settings.json"
        self.settings: dict = self._load()
        self.door: PhoneDoor | None = None
        self.ssh: SshDoor | None = None

    def _load(self) -> dict:
        try:
            return json.loads(self.settings_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {}

    def save(self) -> None:
        self.settings_path.write_text(json.dumps(self.settings, indent=2), encoding="utf-8")

    def update(self, **fields) -> None:
        self.settings.update(fields)
        self.save()

    @property
    def port(self) -> int:
        return int(self.settings.get("port", 8765))

    @property
    def ssh_port(self) -> int:
        return int(self.settings.get("ssh_port", 2222))

    @property
    def mesh(self) -> str:
        return str(self.settings.get("ssh_bind") or "").strip()

    @property
    def is_on(self) -> bool:
        return self.door is not None

    def set_passphrase(self, phrase: str) -> None:
        self.settings["passphrase"] = hash_passphrase(phrase)
        self.save()

    def new_passphrase(self) -> str:
        phrase = new_passphrase(9)
        self.set_passphrase(phrase)
        return phrase

    @property
    def has_passphrase(self) -> bool:
        return bool(self.settings.get("passphrase"))

    def start(self) -> tuple[bool, str]:
        """Open the door. Returns (ok, url or reason)."""
        if self.door is not None:
            return True, self.url
        if not self.has_passphrase:
            return False, "Create a passphrase first — the door will not open without one."
        if not self.mesh:
            return False, "No Meshnet address. Turn Nord Meshnet on, or type the address."
        try:
            self.door = PhoneDoor(self.root, self.settings["passphrase"], port=self.port,
                                  bind=self.mesh, on_unlock=self._unlocked)
            self.door.start()
        except Exception as error:                      # noqa: BLE001 - reported to caller
            self.door = None
            return False, f"{type(error).__name__}: {error}"
        return True, self.url

    def _unlocked(self, address: str) -> dict:
        """The door accepted a passphrase: reveal SSH for that address only."""
        if self.ssh is None:
            self.ssh = SshDoor(self.root, bind=self.mesh, port=self.ssh_port,
                               forward_target=("127.0.0.1", self.port),
                               username="ttv", ttl=60)
        return self.ssh.open(client_ip=address)

    def start_local(self) -> tuple[bool, str]:
        """Loopback-only desktop endpoint; HTTPS remote publishing is separate."""
        if self.door is not None:
            return True,self.url
        if not self.has_passphrase:
            return False,"Create an access phrase first"
        try:
            self.door=PhoneDoor(self.root,self.settings["passphrase"],port=self.port,bind="127.0.0.1",tls=False)
            self.door.start()
            return True,self.url
        except Exception as error:
            self.door=None
            return False,str(error)

    def stop(self) -> None:
        if self.ssh is not None:
            self.ssh.close(reason="toggled off")
            self.ssh = None
        if self.door is not None:
            self.door.stop()
            self.door = None

    @property
    def url(self) -> str:
        if self.door is not None:
            return f"{'https' if self.door.tls else 'http'}://{self.door.bind}:{self.door.port}"
        return f"https://{self.mesh}:{self.port}" if self.mesh else "-"

    def command_line(self) -> str:
        return (f"ssh -p {self.ssh_port} -N -L {self.port}:127.0.0.1:{self.port} "
                f"ttv@{self.mesh}")

    def status(self) -> str:
        if self.door is None:
            return "Off — nothing is listening"
        remaining = self.ssh.remaining() if self.ssh else 0
        window = f"SSH open {remaining}s" if remaining else "SSH closed"
        line = f"On · {self.url} · {window}"
        if self.ssh is not None and self.ssh.firewall and not self.ssh.firewall[0]:
            line += " · firewall rule missing"
        return line

    def log_tail(self, count: int = 14) -> str:
        lines: list[str] = []
        if self.door is not None:
            lines += self.door.log.tail(count)
        path = self.root / "logs" / "phone-ssh.log"
        if self.ssh is not None and path.exists():
            lines += path.read_text(encoding="utf-8").splitlines()[-6:]
        return "\n".join(lines)

    def host_fingerprint(self) -> str:
        return host_key(self.root).get_fingerprint()


class PhoneAccessDialog(QDialog):
    """Setup and status. Closing it never stops the door."""

    def __init__(self, controller: PhoneAccessController, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Phone access")
        self.setMinimumWidth(600)
        self.control = controller

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)

        title = QLabel("Phone access")
        title.setStyleSheet("font-size:17px;font-weight:600;")
        layout.addWidget(title)

        self.summary = QLabel(controller.status())
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)

        form = QFormLayout()
        self.bind_edit = QLineEdit(controller.mesh or detect_mesh_address())
        self.bind_edit.setPlaceholderText("mesh address, e.g. 100.64.0.2")
        form.addRow("Mesh address", self.bind_edit)
        self.port_spin = QSpinBox()
        self.port_spin.setRange(1024, 65535)
        self.port_spin.setValue(controller.port)
        form.addRow("Web port", self.port_spin)
        self.ssh_spin = QSpinBox()
        self.ssh_spin.setRange(1024, 65535)
        self.ssh_spin.setValue(controller.ssh_port)
        form.addRow("SSH port", self.ssh_spin)
        layout.addLayout(form)

        phrase_row = QHBoxLayout()
        self.phrase_label = QLabel("Passphrase: hidden")
        self.phrase_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        phrase_row.addWidget(self.phrase_label, 1)
        new_button = QPushButton("New passphrase")
        new_button.setObjectName("quiet")
        new_button.clicked.connect(self._new_phrase)
        phrase_row.addWidget(new_button)
        layout.addLayout(phrase_row)

        command_row = QHBoxLayout()
        self.command = QLineEdit()
        self.command.setReadOnly(True)
        self.command.setPlaceholderText("the ssh command appears once the door is on")
        command_row.addWidget(self.command, 1)
        copy = QPushButton("Copy")
        copy.setObjectName("quiet")
        copy.clicked.connect(self._copy_command)
        command_row.addWidget(copy)
        layout.addLayout(command_row)

        self.host_label = QLabel("SSH host key: " + controller.host_fingerprint())
        self.host_label.setWordWrap(True)
        self.host_label.setStyleSheet("font-size:12px;")
        self.host_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self.host_label)

        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMinimumHeight(140)
        layout.addWidget(self.log)

        buttons = QHBoxLayout()
        self.toggle_button = QPushButton("Turn phone access off" if controller.is_on
                                         else "Turn phone access on")
        self.toggle_button.clicked.connect(self._toggle)
        buttons.addWidget(self.toggle_button)
        buttons.addStretch()
        close = QPushButton("Close")
        close.setObjectName("quiet")
        close.clicked.connect(self.accept)
        buttons.addWidget(close)
        layout.addLayout(buttons)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._refresh)
        self.timer.start(1200)
        self._refresh()

    def _apply_fields(self) -> None:
        self.control.update(ssh_bind=self.bind_edit.text().strip(),
                            port=self.port_spin.value(),
                            ssh_port=self.ssh_spin.value())

    def _new_phrase(self) -> None:
        self._apply_fields()
        phrase = self.control.new_passphrase()
        self.phrase_label.setText(f"Passphrase: {phrase}   (shown once — write it down)")
        QGuiApplication.clipboard().setText(phrase)

    def _toggle(self) -> None:
        if self.control.is_on:
            self.control.stop()
            self.toggle_button.setText("Turn phone access on")
            self._refresh()
            return
        self._apply_fields()
        ok, detail = self.control.start()
        if ok:
            self.toggle_button.setText("Turn phone access off")
        else:
            QMessageBox.warning(self, "Could not start", detail)
        self._refresh()

    def _refresh(self) -> None:
        self.summary.setText(self.control.status())
        self.command.setText(self.control.command_line() if self.control.is_on else "")
        self.log.setPlainText(self.control.log_tail())

    def _copy_command(self) -> None:
        if self.command.text():
            QGuiApplication.clipboard().setText(self.command.text())
