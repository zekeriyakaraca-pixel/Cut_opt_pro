"""
frontend/widgets/styles.py — CutOpt Pro Tema Stilleri
======================================================
Renk sabitleri, tablo stili ve genel uygulama stili.

A2 eklentisi: get_app_style(colors) ve get_table_style(colors) fabrika
fonksiyonları ile tema geçişi desteklenir.
Mevcut APP_STYLE ve TABLE_STYLE sabitleri geriye uyumluluk için korunur.
"""

from backend.config import RENKLER


# ─────────────────────────────────────────────
#  YARDIMCI
# ─────────────────────────────────────────────
def _btn_hover(bg: str) -> str:
    """Hover için rengi %15 aydınlat."""
    from PySide6.QtGui import QColor
    c = QColor(bg)
    h, s, v, a = c.getHsvF()
    c.setHsvF(h, max(0, s - 0.05), min(1.0, v + 0.15), a)
    return c.name()


# ─────────────────────────────────────────────
#  TABLO STİLİ (modül seviyesi sabit)
# ─────────────────────────────────────────────
TABLE_STYLE = f"""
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

# Geriye uyumluluk için eski isim
_TABLE_STYLE = TABLE_STYLE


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


# ─────────────────────────────────────────────
#  A2 — TEMA FABRİKA FONKSİYONLARI
# ─────────────────────────────────────────────
# Herhangi bir renk sözlüğü alarak stil üretir.
# ThemeManager.get_colors() çıktısını doğrudan geçirebilirsiniz.

def get_table_style(colors: dict) -> str:
    """
    Verilen renk sözlüğüne göre tablo stili üretir.

    Args:
        colors: RENKLER veya LIGHT_RENKLER gibi renk dict'i

    Returns:
        QTableWidget için stylesheet string
    """
    return f"""
    QTableWidget {{
        background-color: {colors['row_even']};
        alternate-background-color: {colors['row_odd']};
        color: {colors['text']};
        gridline-color: {colors['border']};
        border: none;
        border-radius: 6px;
        font-family: 'Segoe UI';
        font-size: 9pt;
        selection-background-color: {colors['accent']};
        selection-color: white;
    }}
    QTableWidget::item {{
        padding: 5px 8px;
        border: none;
    }}
    QTableWidget::item:selected {{
        background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
            stop:0 {colors['accent']}, stop:1 {colors['accent2']});
        color: white;
    }}
    QHeaderView::section {{
        background: {colors['header_bg']};
        color: {colors['accent2']};
        font-family: 'Segoe UI';
        font-size: 9pt;
        font-weight: bold;
        padding: 7px 8px;
        border: none;
        border-right: 1px solid {colors['border']};
        border-bottom: 2px solid {colors['accent']};
    }}
    QScrollBar:vertical {{
        background: {colors['surface']};
        width: 8px; margin: 0;
        border-radius: 4px;
    }}
    QScrollBar::handle:vertical {{
        background: {colors['border']};
        border-radius: 4px;
        min-height: 20px;
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
"""


def get_app_style(colors: dict) -> str:
    """
    Verilen renk sözlüğüne göre uygulama stili üretir.

    Args:
        colors: RENKLER veya LIGHT_RENKLER gibi renk dict'i

    Returns:
        QApplication.setStyleSheet() için stylesheet string
    """
    return f"""
    QMainWindow, QWidget {{
        background-color: {colors['bg']};
        color: {colors['text']};
        font-family: 'Segoe UI';
        font-size: 9pt;
    }}
    QLabel {{ background-color: transparent; }}

    QLineEdit {{
        background-color: {colors['surface2']};
        color: {colors['text']};
        border: 1px solid {colors['border']};
        border-radius: 4px;
        padding: 5px 8px;
        font-size: 9pt;
    }}
    QLineEdit:focus {{ border: 1px solid {colors['accent']}; }}

    QComboBox {{
        background-color: {colors['surface2']};
        color: {colors['text']};
        border: 1px solid {colors['border']};
        border-radius: 4px;
        padding: 5px 8px;
        font-size: 9pt;
        min-height: 22px;
    }}
    QComboBox:focus {{ border: 1px solid {colors['accent']}; }}
    QComboBox QAbstractItemView {{
        background-color: {colors['surface']};
        color: {colors['text']};
        selection-background-color: {colors['accent']};
        selection-color: white;
        border: 1px solid {colors['border']};
    }}
    QComboBox::drop-down {{ border: none; width: 20px; }}

    QTextEdit, QPlainTextEdit {{
        background-color: {colors['surface']};
        color: {colors['text']};
        border: none;
        border-radius: 6px;
        font-family: Consolas;
        font-size: 9pt;
        padding: 12px 16px;
    }}

    QScrollBar:vertical {{
        background: {colors['surface']};
        width: 8px; margin: 0; border-radius: 4px;
    }}
    QScrollBar::handle:vertical {{
        background: {colors['border']};
        border-radius: 4px; min-height: 20px;
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
    QScrollBar:horizontal {{
        background: {colors['surface']};
        height: 8px; margin: 0; border-radius: 4px;
    }}
    QScrollBar::handle:horizontal {{
        background: {colors['border']};
        border-radius: 4px; min-width: 20px;
    }}
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}

    QDialog {{
        background-color: {colors['bg']};
        border: 1px solid {colors['border']};
    }}
    QMessageBox {{ background-color: {colors['surface']}; }}

    QTabWidget::pane {{
        border: none;
        background-color: {colors['surface']};
        border-top: 2px solid {colors['border']};
    }}
    QTabBar::tab {{
        background: transparent;
        color: {colors['text2']};
        padding: 9px 20px;
        border: none;
        border-bottom: 2px solid transparent;
        font-size: 10pt;
        font-family: 'Segoe UI';
    }}
    QTabBar::tab:selected {{
        color: {colors['accent2']};
        border-bottom: 2px solid {colors['accent']};
        font-weight: bold;
    }}
    QTabBar::tab:hover:!selected {{
        color: {colors['text']};
        background: {colors['surface2']};
    }}
    QTabWidget > QWidget {{ background: {colors['surface']}; }}

    QGroupBox {{
        background: {colors['surface']};
        border: 1px solid {colors['border']};
        border-radius: 6px;
        margin-top: 8px;
        font-weight: bold;
        color: {colors['accent2']};
        padding: 8px;
    }}
    QGroupBox::title {{
        subcontrol-origin: margin;
        left: 10px; padding: 0 4px;
    }}

    QRadioButton {{
        color: {colors['text']}; spacing: 6px;
    }}
    QRadioButton::indicator {{
        width: 14px; height: 14px; border-radius: 7px;
        border: 2px solid {colors['text2']};
    }}
    QRadioButton::indicator:checked {{
        background: {colors['accent']};
        border-color: {colors['accent']};
    }}

    QFrame[frameShape="4"], QFrame[frameShape="5"] {{
        color: {colors['border']};
    }}

    QToolTip {{
        background: {colors['surface']};
        color: {colors['text']};
        border: 1px solid {colors['accent']};
        padding: 4px 8px;
        border-radius: 4px;
        font-size: 8pt;
    }}
"""
