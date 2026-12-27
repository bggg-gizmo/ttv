"""Shared desktop interaction guards."""
from PySide6.QtCore import QEvent, QObject
from PySide6.QtWidgets import QApplication, QComboBox


class ComboWheelGuard(QObject):
    def eventFilter(self, watched, event):
        # A wheel over a closed selector should scroll its surrounding page.
        # Open the selector to scroll its choices deliberately.
        if isinstance(watched, QComboBox) and event.type() == QEvent.Type.Wheel:
            return True
        return False


def install_combo_wheel_guard():
    app = QApplication.instance()
    if app is not None and not hasattr(app, "_ttv_combo_wheel_guard"):
        app._ttv_combo_wheel_guard = ComboWheelGuard(app)
        app.installEventFilter(app._ttv_combo_wheel_guard)
