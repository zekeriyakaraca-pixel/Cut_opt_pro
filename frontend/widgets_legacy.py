"""
qt_widgets.py — CutOpt Pro  (lacivert + mavi + turuncu tema)
"""
from PySide6.QtWidgets import (
    QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QAbstractItemView, QSizePolicy, QStyledItemDelegate,
    QComboBox, QLineEdit, QLabel, QHBoxLayout, QWidget,
    QGraphicsOpacityEffect, QGridLayout
)
from PySide6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QColor, QBrush, QFont, QLinearGradient, QPalette

from backend.config import RENKLER

# ─────────────────────────────────────────────
#  BUTON
# ─────────────────────────────────────────────
def _btn_hover(bg: str) -> str:
    """Hover için rengi %15 aydınlat."""
    c = QColor(bg)
    h, s, v, a = c.getHsvF()
    c.setHsvF(h, max(0, s - 0.05), min(1.0, v + 0.15), a)
    return c.name()

def qt_btn(parent, text: str, callback=None, color: str = None) -> QPushButton:
    bg    = color or RENKLER["accent"]
    hover = _btn_hover(bg)
    btn   = QPushButton(text, parent)
    btn.setStyleSheet(f"""
        QPushButton {{
            background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
                stop:0 {bg}, stop:1 {_btn_hover(bg)});
            color: white;
            border: none;
            border-radius: 5px;
            padding: 7px 14px;
            font-family: 'Segoe UI';
            font-size: 9pt;
            font-weight: bold;
        }}
        QPushButton:hover {{
            background: {hover};
            border: 1px solid {RENKLER['accent2']};
        }}
        QPushButton:pressed {{ opacity: 0.8; }}
        QPushButton:disabled {{
            background: {RENKLER['surface2']};
            color: {RENKLER['text2']};
        }}
    """)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    if callback:
        btn.clicked.connect(callback)
    return btn


def qt_icon_btn(parent, text: str, callback=None,
                color: str = None, size: int = 30) -> QPushButton:
    """Geriye uyumluluk — qt_action_btn kullanımı önerilir."""
    bg  = color or RENKLER["surface2"]
    btn = QPushButton(text, parent)
    btn.setFixedSize(size, size)
    btn.setStyleSheet(f"""
        QPushButton {{
            background: {bg};
            color: white;
            border: none;
            border-radius: 5px;
            font-size: 12px;
        }}
        QPushButton:hover {{
            background: {_btn_hover(bg)};
            border: 1px solid {RENKLER['accent']};
        }}
        QPushButton:pressed {{ opacity: 0.8; }}
    """)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    if callback:
        btn.clicked.connect(callback)
    return btn


# SVG ikon sabitleri
_SVG_SIL = """<svg width="13" height="13" viewBox="0 0 16 16" fill="none"
    xmlns="http://www.w3.org/2000/svg">
  <path d="M6 2h4a1 1 0 0 1 1 1H5a1 1 0 0 1 1-1Z" fill="{c}"/>
  <rect x="2" y="4" width="12" height="1.5" rx=".75" fill="{c}"/>
  <path d="M3.5 6.5h9l-.9 7.1a1 1 0 0 1-.99.9H5.39a1 1 0 0 1-.99-.9L3.5 6.5Z"
        stroke="{c}" stroke-width="1.3" fill="none"/>
  <line x1="6.5" y1="9" x2="6.5" y2="12" stroke="{c}"
        stroke-width="1.2" stroke-linecap="round"/>
  <line x1="9.5" y1="9" x2="9.5" y2="12" stroke="{c}"
        stroke-width="1.2" stroke-linecap="round"/>
</svg>"""

_SVG_TEMIZLE = """<svg width="13" height="13" viewBox="0 0 16 16" fill="none"
    xmlns="http://www.w3.org/2000/svg">
  <path d="M2 5h12M2 8h8M2 11h5" stroke="{c}"
        stroke-width="1.4" stroke-linecap="round"/>
  <circle cx="12" cy="11" r="3.2" stroke="{c}" stroke-width="1.3"/>
  <line x1="10.7" y1="11" x2="13.3" y2="11" stroke="{c}"
        stroke-width="1.3" stroke-linecap="round"/>
</svg>"""


def qt_action_btn(parent, tur: str, callback=None,
                  tooltip: str = "") -> QPushButton:
    """
    Stil E: SVG ikon + kısa metin etiketi.
    tur: 'sil'  → kırmızı çöp kutusu + "Sil"
         'temizle' → turuncu liste-eksi + "Temizle"
    """
    if tur == "sil":
        ic   = "#e05252"
        bg   = "#2a0e0e"
        bord = "#7f1d1d"
        hbg  = "#3d1212"
        hbrd = "#e05252"
        etiket = "Sil"
        svg_tmpl = _SVG_SIL
    else:
        ic   = "#f97316"
        bg   = "#1a1508"
        bord = "#78350f"
        hbg  = "#2a1f08"
        hbrd = "#f97316"
        etiket = "Temizle"
        svg_tmpl = _SVG_TEMIZLE

    svg_data = svg_tmpl.replace("{c}", ic)

    from PySide6.QtSvgWidgets import QSvgWidget
    from PySide6.QtWidgets import QHBoxLayout
    from PySide6.QtSvg import QSvgRenderer
    from PySide6.QtCore import QByteArray

    btn = QPushButton(parent)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    if tooltip:
        btn.setToolTip(tooltip)
    btn.setFixedHeight(30)

    btn.setStyleSheet(f"""
        QPushButton {{
            background: {bg};
            color: {ic};
            border: 1px solid {bord};
            border-radius: 6px;
            padding: 0px 10px 0px 6px;
            font-family: 'Segoe UI';
            font-size: 10pt;
            font-weight: 600;
            text-align: left;
        }}
        QPushButton:hover {{
            background: {hbg};
            border-color: {hbrd};
        }}
        QPushButton:pressed {{ opacity: 0.85; }}
    """)

    # SVG ikonu QIcon'a çevir ve metinle birleştir
    from PySide6.QtGui import QIcon, QPainter, QPixmap
    from PySide6.QtCore import QSize, QByteArray
    from PySide6.QtSvg import QSvgRenderer

    renderer = QSvgRenderer(QByteArray(svg_data.encode()))
    pix = QPixmap(13, 13)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    renderer.render(painter)
    painter.end()

    btn.setIcon(QIcon(pix))
    btn.setIconSize(QSize(13, 13))
    btn.setText(f"  {etiket}")

    if callback:
        btn.clicked.connect(callback)
    return btn


# ─────────────────────────────────────────────
#  STOK DURUMU BADGE
# ─────────────────────────────────────────────
def stok_durumu_badge(adet: int) -> QTableWidgetItem:
    item = QTableWidgetItem(str(adet))
    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignVCenter)
    if adet == 0:
        item.setForeground(QBrush(QColor("#e05252")))
        item.setBackground(QBrush(QColor("#2a0a0a")))
    elif adet <= 3:
        item.setForeground(QBrush(QColor("#f97316")))
        item.setBackground(QBrush(QColor("#2a1508")))
    else:
        item.setForeground(QBrush(QColor("#34d399")))
        item.setBackground(QBrush(QColor("#062018")))
    return item


# ─────────────────────────────────────────────
#  TABLO
# ─────────────────────────────────────────────
_TABLE_STYLE = f"""
    QTableWidget {{
        background-color: {RENKLER['row_even']};
        alternate-background-color: {RENKLER['row_odd']};
        color: {RENKLER['text']};
        gridline-color: {RENKLER['border']};
        border: none;
        border-radius: 6px;
        font-family: 'Segoe UI';
        font-size: 9pt;
        selection-background-color: {RENKLER['accent']};
        selection-color: white;
    }}
    QTableWidget::item {{
        padding: 5px 8px;
        border: none;
    }}
    QTableWidget::item:selected {{
        background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
            stop:0 {RENKLER['accent']}, stop:1 #1565a0);
        color: white;
    }}
    QHeaderView::section {{
        background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
            stop:0 #0f1929, stop:1 {RENKLER['header_bg']});
        color: {RENKLER['accent2']};
        font-family: 'Segoe UI';
        font-size: 9pt;
        font-weight: bold;
        padding: 7px 8px;
        border: none;
        border-right: 1px solid {RENKLER['border']};
        border-bottom: 2px solid {RENKLER['accent']};
    }}
    QScrollBar:vertical {{
        background: {RENKLER['surface']};
        width: 8px; margin: 0;
        border-radius: 4px;
    }}
    QScrollBar::handle:vertical {{
        background: {RENKLER['border']};
        border-radius: 4px;
        min-height: 20px;
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
"""

def qt_table(parent, columns: list,
             col_widths: list = None,
             editable: bool = True) -> QTableWidget:
    tbl = QTableWidget(parent)
    tbl.setColumnCount(len(columns))
    tbl.setHorizontalHeaderLabels(columns)
    tbl.setAlternatingRowColors(True)
    tbl.setShowGrid(True)
    tbl.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    tbl.verticalHeader().setVisible(False)
    tbl.horizontalHeader().setHighlightSections(False)
    tbl.setStyleSheet(_TABLE_STYLE)
    tbl.setFont(QFont("Segoe UI", 9))
    tbl.verticalHeader().setDefaultSectionSize(30)
    tbl.setFrameShape(QTableWidget.Shape.NoFrame)
    if col_widths:
        for i, w in enumerate(col_widths):
            tbl.setColumnWidth(i, w)
    else:
        tbl.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    tbl.horizontalHeader().setStretchLastSection(True)
    if not editable:
        tbl.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    return tbl


def table_item(value, center: bool = True,
               editable: bool = True) -> QTableWidgetItem:
    item = QTableWidgetItem(str(value) if value is not None else "")
    if center:
        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignVCenter)
    else:
        item.setTextAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
    if not editable:
        item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
    return item


# ─────────────────────────────────────────────
#  COMBOBOX DELEGATE
# ─────────────────────────────────────────────
class ComboDelegate(QStyledItemDelegate):
    def __init__(self, parent, choices: list):
        super().__init__(parent)
        self._choices = choices

    def createEditor(self, parent, option, index):
        cb = QComboBox(parent)
        cb.addItems(self._choices)
        cb.setStyleSheet(f"""
            QComboBox {{
                background: {RENKLER['surface2']};
                color: {RENKLER['text']};
                border: 1px solid {RENKLER['accent']};
                padding: 2px 6px; font-size: 9pt;
            }}
            QComboBox QAbstractItemView {{
                background: {RENKLER['surface']};
                color: {RENKLER['text']};
                selection-background-color: {RENKLER['accent']};
            }}
        """)
        return cb

    def setEditorData(self, editor, index):
        val = index.data(Qt.ItemDataRole.DisplayRole)
        i   = editor.findText(val)
        if i >= 0:
            editor.setCurrentIndex(i)

    def setModelData(self, editor, model, index):
        model.setData(index, editor.currentText(), Qt.ItemDataRole.EditRole)


# ─────────────────────────────────────────────
#  TOAST BİLDİRİM
# ─────────────────────────────────────────────
class Toast(QLabel):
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
    root = parent
    while root.parent():
        root = root.parent()
    return Toast(root, mesaj, tur, sure_ms)


# ─────────────────────────────────────────────
#  STANDART BOY SEÇİCİ
# ─────────────────────────────────────────────
class StandartBoySecici(QWidget):
    HAZIR_BOYLAR = [6000, 9000, 10000, 12000, 14000, 15000]  # varsayılan

    # Profil tipine göre önerilen boylar (config'den beslenir)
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
        # Profil tipine uygun boy listesi
        self.HAZIR_BOYLAR = self.TIP_BOYLAR.get(profil_tipi, self.TIP_BOYLAR["PROFIL"])
        # Varsayılanı listedeki ilk boya sabitle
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
            v = int(txt.replace(",","").replace(".",""))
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
        return self._secili

    def set_secili(self, boy: int):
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


# ─────────────────────────────────────────────
#  GENEL STİL — CutOpt Pro Teması
# ─────────────────────────────────────────────
APP_STYLE = f"""
    QMainWindow, QWidget {{
        background-color: {RENKLER['bg']};
        color: {RENKLER['text']};
        font-family: 'Segoe UI';
        font-size: 9pt;
    }}
    QLabel {{ background-color: transparent; }}

    QLineEdit {{
        background-color: {RENKLER['surface2']};
        color: {RENKLER['text']};
        border: 1px solid {RENKLER['border']};
        border-radius: 4px;
        padding: 5px 8px;
        font-size: 9pt;
    }}
    QLineEdit:focus {{ border: 1px solid {RENKLER['accent']}; }}

    QComboBox {{
        background-color: {RENKLER['surface2']};
        color: {RENKLER['text']};
        border: 1px solid {RENKLER['border']};
        border-radius: 4px;
        padding: 5px 8px;
        font-size: 9pt;
        min-height: 22px;
    }}
    QComboBox:focus {{ border: 1px solid {RENKLER['accent']}; }}
    QComboBox QAbstractItemView {{
        background-color: {RENKLER['surface']};
        color: {RENKLER['text']};
        selection-background-color: {RENKLER['accent']};
        selection-color: white;
        border: 1px solid {RENKLER['border']};
    }}
    QComboBox::drop-down {{ border: none; width: 20px; }}

    QTextEdit, QPlainTextEdit {{
        background-color: {RENKLER['surface']};
        color: {RENKLER['text']};
        border: none;
        border-radius: 6px;
        font-family: Consolas;
        font-size: 9pt;
        padding: 12px 16px;
    }}

    QScrollBar:vertical {{
        background: {RENKLER['surface']};
        width: 8px; margin: 0; border-radius: 4px;
    }}
    QScrollBar::handle:vertical {{
        background: {RENKLER['border']};
        border-radius: 4px; min-height: 20px;
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
    QScrollBar:horizontal {{
        background: {RENKLER['surface']};
        height: 8px; margin: 0; border-radius: 4px;
    }}
    QScrollBar::handle:horizontal {{
        background: {RENKLER['border']};
        border-radius: 4px; min-width: 20px;
    }}
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}

    QDialog {{
        background-color: {RENKLER['bg']};
        border: 1px solid {RENKLER['border']};
    }}
    QMessageBox {{ background-color: {RENKLER['surface']}; }}

    QTabWidget::pane {{
        border: none;
        background-color: {RENKLER['surface']};
        border-top: 2px solid {RENKLER['border']};
    }}
    QTabBar::tab {{
        background: transparent;
        color: {RENKLER['text2']};
        padding: 9px 20px;
        border: none;
        border-bottom: 2px solid transparent;
        font-size: 10pt;
        font-family: 'Segoe UI';
    }}
    QTabBar::tab:selected {{
        color: {RENKLER['accent2']};
        border-bottom: 2px solid {RENKLER['accent']};
        font-weight: bold;
    }}
    QTabBar::tab:hover:!selected {{
        color: {RENKLER['text']};
        background: {RENKLER['surface2']};
    }}
    QTabWidget > QWidget {{ background: {RENKLER['surface']}; }}

    QGroupBox {{
        background: {RENKLER['surface']};
        border: 1px solid {RENKLER['border']};
        border-radius: 6px;
        margin-top: 8px;
        font-weight: bold;
        color: {RENKLER['accent2']};
        padding: 8px;
    }}
    QGroupBox::title {{
        subcontrol-origin: margin;
        left: 10px; padding: 0 4px;
    }}

    QRadioButton {{
        color: {RENKLER['text']}; spacing: 6px;
    }}
    QRadioButton::indicator {{
        width: 14px; height: 14px; border-radius: 7px;
        border: 2px solid {RENKLER['text2']};
    }}
    QRadioButton::indicator:checked {{
        background: {RENKLER['accent']};
        border-color: {RENKLER['accent']};
    }}

    QFrame[frameShape="4"], QFrame[frameShape="5"] {{
        color: {RENKLER['border']};
    }}

    QToolTip {{
        background: {RENKLER['surface']};
        color: {RENKLER['text']};
        border: 1px solid {RENKLER['accent']};
        padding: 4px 8px;
        border-radius: 4px;
        font-size: 8pt;
    }}
"""
