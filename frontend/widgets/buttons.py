"""
frontend/widgets/buttons.py — Buton Widget Fabrikaları
=======================================================
Standart buton, ikon butonu ve aksiyon butonu fabrika fonksiyonları.
"""

from PySide6.QtWidgets import QPushButton
from PySide6.QtCore import Qt

from backend.config import RENKLER
from frontend.widgets.styles import _btn_hover


# SVG ikon sabitleri (dahili kullanım)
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


def qt_btn(parent, text: str, callback=None, color: str = None) -> QPushButton:
    """Standart aksan renkli düğme."""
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


def qt_action_btn(parent, tur: str, callback=None,
                  tooltip: str = "") -> QPushButton:
    """
    Stil E: SVG ikon + kısa metin etiketi.
    tur: 'sil'      → kırmızı çöp kutusu + "Sil"
         'temizle'  → turuncu liste-eksi + "Temizle"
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

    from PySide6.QtSvg import QSvgRenderer
    from PySide6.QtGui import QIcon, QPainter, QPixmap
    from PySide6.QtCore import QSize, QByteArray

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
