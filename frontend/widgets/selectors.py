"""
frontend/widgets/selectors.py — Seçim Widget'ları
==================================================
Standart boy seçici ve diğer özel seçim bileşenleri.
"""

from PySide6.QtWidgets import QPushButton, QLineEdit, QWidget, QGridLayout
from PySide6.QtCore import Qt

from backend.config import RENKLER


class StandartBoySecici(QWidget):
    """
    Kart tabanlı standart boy seçici.

    Profil tipine göre önerilen boyları kart olarak gösterir.
    Özel boy girişi için "Özel" seçeneği mevcuttur.

    Kullanım:
        secici = StandartBoySecici(parent, varsayilan=6000, profil_tipi="IPE")
        boy = secici.secili_boy()
    """

    HAZIR_BOYLAR = [6000, 9000, 10000, 12000, 14000, 15000]  # varsayılan

    # Profil tipine göre önerilen boylar
    TIP_BOYLAR = {
        "PROFIL": [6000, 9000, 10000, 12000, 14000, 15000],
        "CHS":    [6000, 12000],
        "L":      [6000, 9000, 12000],
        "RHS":    [6000, 9000, 12000],
        "LAMA":   [6000, 12000],
        "CUBUK":  [3000, 6000],
    }

    def __init__(self, parent=None, varsayilan: int = 6000,
                 profil_tipi: str = "PROFIL"):
        super().__init__(parent)
        self._secili    = varsayilan
        self._ozel_mod  = False
        self._kartlar   = []
        self.HAZIR_BOYLAR = self.TIP_BOYLAR.get(profil_tipi, self.TIP_BOYLAR["PROFIL"])
        if varsayilan not in self.HAZIR_BOYLAR:
            self._secili = self.HAZIR_BOYLAR[0]
        self._build()

    def _build(self):
        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(6)
        tum = self.HAZIR_BOYLAR + ["ozel"]
        for i, val in enumerate(tum):
            row, col = divmod(i, 3)
            kart = QPushButton()
            kart.setCursor(Qt.CursorShape.PointingHandCursor)
            kart.setCheckable(True)
            if val == "ozel":
                kart.setText("+ Özel\nmm gir")
                kart.setProperty("ozel", True)
                kart.clicked.connect(self._ozel_tiklandi)
            else:
                kart.setText(f"{val//1000} m\n{val:,} mm")
                kart.setProperty("boy", val)
                kart.clicked.connect(lambda checked, v=val: self._kart_sec(v))
                if val == self._secili:
                    kart.setChecked(True)
            kart.setFixedHeight(52)
            self._kartlar.append(kart)
            grid.addWidget(kart, row, col)
        self._ozel_e = QLineEdit()
        self._ozel_e.setPlaceholderText("Örn: 11000")
        self._ozel_e.setVisible(False)
        self._ozel_e.textChanged.connect(self._ozel_degisti)
        grid.addWidget(self._ozel_e, 2, 0, 1, 3)
        self._stil_guncelle()

    def _kart_sec(self, val: int):
        self._secili   = val
        self._ozel_mod = False
        self._ozel_e.setVisible(False)
        for k in self._kartlar:
            k.setChecked(k.property("boy") == val)
        self._stil_guncelle()

    def _ozel_tiklandi(self):
        self._ozel_mod = True
        self._ozel_e.setVisible(True)
        self._ozel_e.setFocus()
        for k in self._kartlar:
            k.setChecked(k.property("ozel") is True)
        self._stil_guncelle()

    def _ozel_degisti(self, txt):
        try:
            v = int(txt.replace(",", "").replace(".", ""))
            if v > 0:
                self._secili = v
        except Exception:
            pass

    def _stil_guncelle(self):
        for k in self._kartlar:
            if k.isChecked():
                k.setStyleSheet(f"""
                    QPushButton {{
                        background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
                            stop:0 #0e2a4a, stop:1 #0a1e36);
                        border: 2px solid {RENKLER['accent']};
                        border-radius: 6px;
                        color: {RENKLER['accent2']};
                        font-family: 'Segoe UI'; font-size: 9pt; font-weight: bold;
                    }}
                """)
            else:
                k.setStyleSheet(f"""
                    QPushButton {{
                        background: {RENKLER['surface2']};
                        border: 1px solid {RENKLER['border']};
                        border-radius: 6px;
                        color: {RENKLER['text']};
                        font-family: 'Segoe UI'; font-size: 9pt;
                    }}
                    QPushButton:hover {{
                        border-color: {RENKLER['accent']};
                        color: {RENKLER['accent2']};
                        background: #152035;
                    }}
                """)
        self._ozel_e.setStyleSheet(f"""
            QLineEdit {{
                background: {RENKLER['surface2']};
                border: 2px solid {RENKLER['accent']};
                border-radius: 5px;
                color: {RENKLER['text']};
                padding: 5px 10px;
                font-size: 10pt; font-weight: bold;
            }}
        """)

    def secili_boy(self) -> int:
        """Seçili stok boyunu döndürür."""
        return self._secili

    def set_secili(self, boy: int):
        """Programatik olarak bir boy seç."""
        if boy in self.HAZIR_BOYLAR:
            self._kart_sec(boy)
        else:
            self._secili = boy
            self._ozel_mod = True
            for k in self._kartlar:
                k.setChecked(k.property("ozel") is True)
            self._ozel_e.setVisible(True)
            self._ozel_e.setText(str(boy))
            self._stil_guncelle()
