"""
frontend/widgets/search_bar.py — Gelişmiş Arama & Filtreleme Widget
======================================================================
Stok ve Parça sayfalarında kullanılan arama çubuğu.

Özellikler:
- Metin araması (250ms debounce)
- Profil tipi filtresi
- Sıralama seçimi (A-Z, Z-A, Boy, Adet)
- Temizle butonu

Kullanım:
    from frontend.widgets.search_bar import SearchBar

    search_bar = SearchBar(parent, profil_listesi=["IPE200", "SHS80X80X8"])
    search_bar.arama_degisti.connect(lambda text, filters: print(text, filters))
"""

from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QLineEdit, QComboBox,
    QPushButton, QLabel
)
from PySide6.QtCore import Signal, QTimer, Qt
from PySide6.QtGui import QIcon

from backend.config import RENKLER


class SearchBar(QWidget):
    """
    Gelişmiş arama ve filtreleme widget'ı.

    Signals:
        arama_degisti(str, dict): Arama metni veya filtre değiştiğinde emit edilir.
            - str: arama metni
            - dict: filtreler {"profil_filtre": str, "siralama": str, "siralama_yon": str}
    """

    arama_degisti = Signal(str, dict)

    def __init__(self, parent=None, profil_listesi: list[str] = None):
        """
        Args:
            parent: Üst widget
            profil_listesi: Filtre için kullanılacak profil listesi
        """
        super().__init__(parent)
        self._profil_listesi = profil_listesi or []
        self._debounce_timer = QTimer(self)
        self._debounce_timer.setSingleShot(True)
        self._debounce_timer.timeout.connect(self._emit_arama_degisti)

        self._build_ui()

    def _build_ui(self):
        """UI bileşenlerini oluşturur."""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(8)

        # Arama ikonu label
        search_icon_lbl = QLabel("🔍")
        search_icon_lbl.setStyleSheet(f"font-size: 14pt; color: {RENKLER['text2']};")
        layout.addWidget(search_icon_lbl)

        # Arama kutusu
        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("Ara... (profil, boy, kalite)")
        self._search_input.setStyleSheet(f"""
            QLineEdit {{
                background: {RENKLER['surface2']};
                color: {RENKLER['text']};
                border: 1px solid {RENKLER['border']};
                border-radius: 4px;
                padding: 6px 10px;
                font-size: 10pt;
            }}
            QLineEdit:focus {{
                border-color: {RENKLER['accent']};
            }}
        """)
        self._search_input.textChanged.connect(self._on_text_changed)
        layout.addWidget(self._search_input, stretch=2)

        # Profil filtresi
        filtre_lbl = QLabel("Profil:")
        filtre_lbl.setStyleSheet(f"color: {RENKLER['text2']}; font-size: 9pt;")
        layout.addWidget(filtre_lbl)

        self._profil_combo = QComboBox()
        self._profil_combo.addItem("Tümü")
        for profil in self._profil_listesi:
            self._profil_combo.addItem(profil)
        self._profil_combo.setStyleSheet(f"""
            QComboBox {{
                background: {RENKLER['surface2']};
                color: {RENKLER['text']};
                border: 1px solid {RENKLER['border']};
                border-radius: 4px;
                padding: 4px 8px;
                min-width: 120px;
            }}
            QComboBox:hover {{
                border-color: {RENKLER['accent']};
            }}
            QComboBox::drop-down {{
                border: none;
            }}
            QComboBox::down-arrow {{
                image: none;
                border-left: 4px solid transparent;
                border-right: 4px solid transparent;
                border-top: 5px solid {RENKLER['text']};
                margin-right: 8px;
            }}
        """)
        self._profil_combo.currentTextChanged.connect(self._on_filter_changed)
        layout.addWidget(self._profil_combo)

        # Sıralama seçimi
        siralama_lbl = QLabel("Sırala:")
        siralama_lbl.setStyleSheet(f"color: {RENKLER['text2']}; font-size: 9pt;")
        layout.addWidget(siralama_lbl)

        self._siralama_combo = QComboBox()
        self._siralama_combo.addItems([
            "Profil (A-Z)",
            "Profil (Z-A)",
            "Boy (Küçük → Büyük)",
            "Boy (Büyük → Küçük)",
            "Adet (Az → Çok)",
            "Adet (Çok → Az)"
        ])
        self._siralama_combo.setStyleSheet(f"""
            QComboBox {{
                background: {RENKLER['surface2']};
                color: {RENKLER['text']};
                border: 1px solid {RENKLER['border']};
                border-radius: 4px;
                padding: 4px 8px;
                min-width: 150px;
            }}
            QComboBox:hover {{
                border-color: {RENKLER['accent']};
            }}
            QComboBox::drop-down {{
                border: none;
            }}
            QComboBox::down-arrow {{
                image: none;
                border-left: 4px solid transparent;
                border-right: 4px solid transparent;
                border-top: 5px solid {RENKLER['text']};
                margin-right: 8px;
            }}
        """)
        self._siralama_combo.currentIndexChanged.connect(self._on_filter_changed)
        layout.addWidget(self._siralama_combo)

        # Temizle butonu
        self._clear_btn = QPushButton("✕ Temizle")
        self._clear_btn.setStyleSheet(f"""
            QPushButton {{
                background: {RENKLER['surface2']};
                color: {RENKLER['text2']};
                border: 1px solid {RENKLER['border']};
                border-radius: 4px;
                padding: 4px 12px;
                font-size: 9pt;
            }}
            QPushButton:hover {{
                background: {RENKLER['danger']};
                color: white;
                border-color: {RENKLER['danger']};
            }}
        """)
        self._clear_btn.clicked.connect(self.clear)
        self._clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        layout.addWidget(self._clear_btn)

    def _on_text_changed(self, text: str):
        """Arama metni değiştiğinde 250ms debounce ile sinyal emit eder."""
        self._debounce_timer.stop()
        self._debounce_timer.start(250)  # 250ms

    def _on_filter_changed(self):
        """Filtre değiştiğinde hemen sinyal emit eder."""
        self._emit_arama_degisti()

    def _emit_arama_degisti(self):
        """Arama metni ve filtreleri emit eder."""
        text = self._search_input.text().strip()
        filters = self.get_filters()
        self.arama_degisti.emit(text, filters)

    def get_text(self) -> str:
        """Arama metnini döndürür."""
        return self._search_input.text().strip()

    def get_filters(self) -> dict:
        """
        Mevcut filtre ayarlarını döndürür.

        Returns:
            dict: {
                "profil_filtre": str,
                "siralama": str,         # "cinsi" | "stok_boyu" | "adet"
                "siralama_yon": str      # "asc" | "desc"
            }
        """
        profil_filtre = self._profil_combo.currentText()

        # Sıralama seçimine göre alan ve yön belirle
        siralama_idx = self._siralama_combo.currentIndex()
        siralama_mapping = {
            0: ("cinsi", "asc"),       # Profil (A-Z)
            1: ("cinsi", "desc"),      # Profil (Z-A)
            2: ("stok_boyu", "asc"),   # Boy (Küçük → Büyük)
            3: ("stok_boyu", "desc"),  # Boy (Büyük → Küçük)
            4: ("adet", "asc"),        # Adet (Az → Çok)
            5: ("adet", "desc"),       # Adet (Çok → Az)
        }

        siralama, siralama_yon = siralama_mapping.get(siralama_idx, ("cinsi", "asc"))

        return {
            "profil_filtre": profil_filtre,
            "siralama": siralama,
            "siralama_yon": siralama_yon
        }

    def clear(self):
        """Tüm arama ve filtreleri temizler."""
        self._search_input.clear()
        self._profil_combo.setCurrentIndex(0)  # "Tümü"
        self._siralama_combo.setCurrentIndex(0)  # Varsayılan sıralama
        self._emit_arama_degisti()

    def update_profil_listesi(self, profil_listesi: list[str]):
        """
        Profil listesini günceller (dinamik güncelleme için).

        Args:
            profil_listesi: Yeni profil listesi
        """
        current_selection = self._profil_combo.currentText()
        
        self._profil_combo.blockSignals(True)
        self._profil_combo.clear()
        self._profil_combo.addItem("Tümü")

        for profil in profil_listesi:
            self._profil_combo.addItem(profil)

        # Önceki seçimi koru (mümkünse)
        idx = self._profil_combo.findText(current_selection)
        if idx >= 0:
            self._profil_combo.setCurrentIndex(idx)
        else:
            self._profil_combo.setCurrentIndex(0)
            
        self._profil_combo.blockSignals(False)
