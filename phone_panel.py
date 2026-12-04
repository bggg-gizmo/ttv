"""Phone access panel: turns the door on, hands out the passphrase, shows the log.

The panel owns nothing security-critical. It stores the passphrase record (scrypt), a
port and an address, and it starts and stops the two modules that do the work:
phone_server (HTTPS door on loopback) and phone_ssh (60-second SSH window that opens
only when the passphrase is accepted).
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


class PhoneAccessDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Phone access")
        self.setMinimumWidth(560)
        self.root = phone_root()
        self.settings_path = self.root / "settings.json"
        self.settings = self._load_settings()
        self.door: PhoneDoor | None = None
        self.ssh: SshDoor | None = None
        self._phrase: str = ""

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)

        title = QLabel("Phone access")
        title.setStyleSheet("font-size:17px;font-weight:600;")
        layout.addWidget(title)
        self.summary = QLabel("Off. Nothing is listening.")
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)

        form = QFormLayout()
        self.bind_edit = QLineEdit(self.settings.get("ssh_bind") or detect_mesh_address())
        self.bind_edit.setPlaceholderText("mesh address, e.g. 100.103.241.231")
        form.addRow("Mesh address", self.bind_edit)

        self.port_spin = QSpinBox()
        self.port_spin.setRange(1024, 65535)
        self.port_spin.setValue(int(self.settings.get("port", 8765)))
        form.addRow("Web port", self.port_spin)

        self.ssh_spin = QSpinBox()
        self.ssh_spin.setRange(1024, 65535)
        self.ssh_spin.setValue(int(self.settings.get("ssh_port", 2222)))
        form.addRow("SSH port", self.ssh_spin)
        layout.addLayout(form)

        phrase_row = QHBoxLayout()
        self.phrase_label = QLabel("Passphrase: hidden")
        self.phrase_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        phrase_row.addWidget(self.phrase_label, 1)
        self.phrase_button = QPushButton("New passphrase")
        self.phrase_button.setObjectName("quiet")
        self.phrase_button.clicked.connect(self._new_phrase)
        phrase_row.addWidget(self.phrase_button)
        layout.addLayout(phrase_row)

        command_row = QHBoxLayout()
        self.command = QLineEdit()
        self.command.setReadOnly(True)
        self.command.setPlaceholderText("the ssh command appears once the door is on")
        command_row.addWidget(self.command, 1)
        self.copy_button = QPushButton("Copy")
        self.copy_button.setObjectName("quiet")
        self.copy_button.clicked.connect(self._copy_command)
        command_row.addWidget(self.copy_button)
        layout.addLayout(command_row)

        self.host_label = QLabel("SSH host key: " + host_key(self.root).get_fingerprint())
        self.host_label.setWordWrap(True)
        self.host_label.setStyleSheet("font-size:12px;")
        self.host_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self.host_label)

        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMinimumHeight(150)
        layout.addWidget(self.log)

        buttons = QHBoxLayout()
        self.start_button = QPushButton("Start phone access")
        self.start_button.clicked.connect(self._toggle)
        buttons.addWidget(self.start_button)
        buttons.addStretch()
        close = QPushButton("Close")
        close.setObjectName("quiet")
        close.clicked.connect(self.reject)
        buttons.addWidget(close)
        layout.addLayout(buttons)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._refresh)
        self.timer.start(1500)
        self._refresh()

    # ---- settings -----------------------------------------------------------
    def _load_settings(self) -> dict:
        try:
            return json.loads(self.settings_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {}

    def _save_settings(self) -> None:
        self.settings.update({"port": self.port_spin.value(),
                              "ssh_port": self.ssh_spin.value(),
                              "ssh_bind": self.bind_edit.text().strip()})
        self.settings_path.write_text(json.dumps(self.settings, indent=2), encoding="utf-8")

    # ---- passphrase ---------------------------------------------------------
    def _new_phrase(self) -> None:
        phrase = new_passphrase(9)
        self.settings["passphrase"] = hash_passphrase(phrase)
        self._save_settings()
        self._phrase = phrase
        self.phrase_label.setText(f"Passphrase: {phrase}   (shown once — write it down)")
        QGuiApplication.clipboard().setText(phrase)

    def _current_record(self) -> str:
        if self._phrase:
            return hash_passphrase(self._phrase) if not self.settings.get("passphrase") \
                else self.settings["passphrase"]
        return self.settings.get("passphrase", "")

    # ---- door lifecycle -----------------------------------------------------
    def _toggle(self) -> None:
        if self.door is None:
            self._start()
        else:
            self._stop()

    def _start(self) -> None:
        record = self._current_record()
        if not record:
            QMessageBox.information(self, "Passphrase needed",
                                    "Create a passphrase first — the door will not open without one.")
            return
        mesh = self.bind_edit.text().strip()
        if not mesh:
            QMessageBox.information(self, "Mesh address needed",
                                    "Enter the Meshnet address of this PC (Nord Meshnet must be on).")
            return
        self._save_settings()
        try:
            self.door = PhoneDoor(self.root, record, port=self.port_spin.value(),
                                  bind="127.0.0.1", on_unlock=self._unlocked)
            self.door.start()
        except Exception as error:                      # noqa: BLE001 - shown to the user
            self.door = None
            QMessageBox.warning(self, "Could not start", f"{type(error).__name__}: {error}")
            return
        self.start_button.setText("Stop phone access")
        self._refresh()

    def _unlocked(self, address: str) -> dict:
        """Called by the door the moment a passphrase is accepted."""
        mesh = self.bind_edit.text().strip()
        if self.ssh is None:
            self.ssh = SshDoor(self.root, bind=mesh, port=self.ssh_spin.value(),
                               forward_target=("127.0.0.1", self.port_spin.value()),
                               username="ttv", ttl=60)
        return self.ssh.open(client_ip=address)

    def _stop(self) -> None:
        if self.ssh is not None:
            self.ssh.close(reason="door stopped")
            self.ssh = None
        if self.door is not None:
            self.door.stop()
            self.door = None
        self.start_button.setText("Start phone access")
        self._refresh()

    # ---- display ------------------------------------------------------------
    def _refresh(self) -> None:
        if self.door is None:
            self.summary.setText("Off. Nothing is listening.")
            self.command.clear()
            self.log.setPlainText("")
            return
        port = self.door.port
        mesh = self.bind_edit.text().strip()
        self.command.setText(f"ssh -p {self.ssh_spin.value()} -N -L {port}:127.0.0.1:{port} "
                             f"ttv@{mesh}")
        remaining = self.ssh.remaining() if self.ssh else 0
        state = (f"On. https://127.0.0.1:{port} local only. "
                 f"SSH window: {'open, ' + str(remaining) + 's left' if remaining else 'closed'}.")
        if self.ssh is not None and self.ssh.firewall and not self.ssh.firewall[0]:
            state += " Firewall rule not added (needs one admin approval)."
        self.summary.setText(state)
        lines = self.door.log.tail(12)
        if self.ssh is not None:
            lines += self.ssh.log.path.read_text(encoding="utf-8").splitlines()[-6:] \
                if self.ssh.log.path.exists() else []
        self.log.setPlainText("\n".join(lines))

    def _copy_command(self) -> None:
        if self.command.text():
            QGuiApplication.clipboard().setText(self.command.text())

    def closeEvent(self, event) -> None:      # noqa: N802 - Qt naming
        self._stop()
        super().closeEvent(event)

    def done(self, result: int) -> None:      # noqa: D401 - Qt override
        self._stop()
        super().done(result)
