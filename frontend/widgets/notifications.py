"""
frontend/widgets/notifications.py — Toast Bildirim Sistemi
===========================================================
Animasyonlu, renk kodlu, otomatik kaybolan toast bildirimleri.

Kullanım:
    toast(parent, "Kayıt eklendi", "success")
    toast(parent, "Stok yetersiz", "warning")
    toast(parent, "Hata oluştu", "error")
    toast(parent, "İşlem başladı", "info")
"""

from PySide6.QtWidgets import QLabel, QGraphicsOpacityEffect
from PySide6.QtCore import QTimer, QPropertyAnimation, QEasingCurve


class Toast(QLabel):
    """Animasyonlu toast bildirimi."""

    _RENKLER = {
        "success": ("#34d399", "#062018"),
        "warning": ("#f97316", "#2a1508"),
        "error":   ("#e05252", "#2a0a0a"),
        "info":    ("#56c8f5", "#061828"),
    }

    def __init__(self, parent, mesaj: str, tur: str = "info", sure_ms: int = 3000):
        super().__init__(parent)
        kenar, arkaplan = self._RENKLER.get(tur, self._RENKLER["info"])
        self.setText(f"  {mesaj}  ")
        self.setStyleSheet(f"""
            QLabel {{
                background-color: {arkaplan};
                color: {kenar};
                border: 1px solid {kenar};
                border-left: 4px solid {kenar};
                border-radius: 6px;
                padding: 8px 14px;
                font-size: 9pt;
                font-family: 'Segoe UI';
            }}
        """)
        self.setWordWrap(True)
        self.setMaximumWidth(340)
        self.adjustSize()
        p = parent
        self.move(p.width() - self.width() - 16,
                  p.height() - self.height() - 16)
        self.raise_()
        self.show()
        self._eff = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self._eff)
        self._eff.setOpacity(1.0)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._fade_out)
        self._timer.start(sure_ms)

    def _fade_out(self):
        self._anim = QPropertyAnimation(self._eff, b"opacity", self)
        self._anim.setDuration(400)
        self._anim.setStartValue(1.0)
        self._anim.setEndValue(0.0)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.finished.connect(self.deleteLater)
        self._anim.start()


def toast(parent, mesaj: str, tur: str = "info", sure_ms: int = 3000) -> Toast:
    """Üst pencerede toast bildirimi göster."""
    root = parent
    while root.parent():
        root = root.parent()
    return Toast(root, mesaj, tur, sure_ms)
