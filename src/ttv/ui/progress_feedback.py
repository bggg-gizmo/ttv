"""Visible percentages and a gentle working pulse for native progress bars."""
import math
import time
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QProgressBar


def install(window):
    timer=QTimer(window)
    def update():
        alpha=round(155+85*(math.sin(time.monotonic()*3.2)+1)/2)
        for bar in window.findChildren(QProgressBar):
            bar.setTextVisible(True)
            bar.setFormat("%p% done")
            active=bool(bar.property("ttvActive"))
            base="QProgressBar{color:#f4edf9;text-align:center;font-size:12px;min-height:20px;max-height:20px;}"
            if active:
                bar.setStyleSheet(base+f"QProgressBar{{border:1px solid rgba(177,123,255,{alpha});}} QProgressBar::chunk{{background:rgba(156,101,220,{alpha});}}")
            elif bar.property("ttvWasPulsing") or not bar.property("ttvPercentageStyled"):
                bar.setStyleSheet(base)
            bar.setProperty("ttvPercentageStyled",True)
            bar.setProperty("ttvWasPulsing",active)
    timer.timeout.connect(update);timer.start(120);update()
    window.progress_feedback_timer=timer
