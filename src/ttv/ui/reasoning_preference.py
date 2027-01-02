"""One in-memory display preference shared by native panels; no polling I/O."""
from PySide6.QtCore import QObject,Signal


class ReasoningPreference(QObject):
    changed=Signal(bool)
    def __init__(self,owner):
        super().__init__(owner)
        from ttv.voice.ttv_core import read_settings
        self.enabled=bool(read_settings().get('show_model_reasoning',True))
    def set_enabled(self,enabled):
        enabled=bool(enabled)
        if enabled==self.enabled:return
        from ttv.voice.ttv_core import save_settings
        save_settings({'show_model_reasoning':enabled})
        self.enabled=enabled;self.changed.emit(enabled)


def preference(owner):
    if not hasattr(owner,'_reasoning_preference'):
        owner._reasoning_preference=ReasoningPreference(owner)
    return owner._reasoning_preference
