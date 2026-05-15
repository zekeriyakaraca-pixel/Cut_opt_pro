"""
tests/test_search_bar.py — SearchBar Widget Testleri
=====================================================
SearchBar widget'ının fonksiyonelliğini test eder.
"""

import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QTimer
from PySide6.QtTest import QTest

from frontend.widgets.search_bar import SearchBar


@pytest.fixture(scope="session")
def qt_app():
    """QApplication instance oluşturur (tüm testler için)."""
    app = QApplication.instance() or QApplication([])
    yield app


@pytest.fixture
def search_bar(qt_app):
    """SearchBar widget instance oluşturur."""
    profil_listesi = ["IPE200", "SHS80X80X8", "CHS42.4X2.6"]
    widget = SearchBar(profil_listesi=profil_listesi)
    yield widget
    widget.deleteLater()


def test_search_bar_init(search_bar):
    """SearchBar widget'ı doğru başlatılıyor mu?"""
    assert search_bar is not None
    assert search_bar.get_text() == ""
    assert search_bar.get_filters()["profil_filtre"] == "Tümü"
    assert search_bar.get_filters()["siralama"] == "cinsi"
    assert search_bar.get_filters()["siralama_yon"] == "asc"


def test_search_text_change(search_bar, qtbot):
    """Arama metni değiştiğinde sinyal emit ediliyor mu?"""
    signal_emitted = []

    def on_arama_degisti(text, filters):
        signal_emitted.append((text, filters))

    search_bar.arama_degisti.connect(on_arama_degisti)

    # Metin gir
    search_bar._search_input.setText("IPE200")

    # 250ms debounce bekle
    qtbot.wait(300)

    assert len(signal_emitted) == 1
    assert signal_emitted[0][0] == "IPE200"


def test_profil_filter_change(search_bar):
    """Profil filtresi değiştiğinde sinyal emit ediliyor mu?"""
    signal_emitted = []

    def on_arama_degisti(text, filters):
        signal_emitted.append((text, filters))

    search_bar.arama_degisti.connect(on_arama_degisti)

    # Profil filtresi değiştir
    search_bar._profil_combo.setCurrentText("IPE200")

    assert len(signal_emitted) == 1
    assert signal_emitted[0][1]["profil_filtre"] == "IPE200"


def test_sorting_change(search_bar):
    """Sıralama değiştiğinde filtreler doğru güncelleniyor mu?"""
    # Profil (Z-A) seç (index 1)
    search_bar._siralama_combo.setCurrentIndex(1)
    filters = search_bar.get_filters()
    assert filters["siralama"] == "cinsi"
    assert filters["siralama_yon"] == "desc"

    # Boy (Küçük → Büyük) seç (index 2)
    search_bar._siralama_combo.setCurrentIndex(2)
    filters = search_bar.get_filters()
    assert filters["siralama"] == "stok_boyu"
    assert filters["siralama_yon"] == "asc"

    # Adet (Çok → Az) seç (index 5)
    search_bar._siralama_combo.setCurrentIndex(5)
    filters = search_bar.get_filters()
    assert filters["siralama"] == "adet"
    assert filters["siralama_yon"] == "desc"


def test_clear_button(search_bar, qtbot):
    """Temizle butonu tüm değerleri sıfırlıyor mu?"""
    # Değerleri ayarla
    search_bar._search_input.setText("Test")
    search_bar._profil_combo.setCurrentIndex(1)  # İlk profil
    search_bar._siralama_combo.setCurrentIndex(3)  # Boy (Büyük → Küçük)

    # Temizle
    search_bar.clear()

    # Bekle (sinyal için)
    qtbot.wait(50)

    # Kontrol et
    assert search_bar.get_text() == ""
    assert search_bar.get_filters()["profil_filtre"] == "Tümü"
    assert search_bar.get_filters()["siralama"] == "cinsi"
    assert search_bar.get_filters()["siralama_yon"] == "asc"


def test_update_profil_listesi(search_bar):
    """Profil listesi dinamik olarak güncellenebiliyor mu?"""
    # İlk profil seç
    search_bar._profil_combo.setCurrentText("IPE200")

    # Yeni liste ile güncelle (IPE200 hala mevcut)
    yeni_liste = ["IPE200", "IPE300", "HEA200"]
    search_bar.update_profil_listesi(yeni_liste)

    # Seçim korunmalı
    assert search_bar.get_filters()["profil_filtre"] == "IPE200"

    # ComboBox'ta yeni profiller olmalı
    assert search_bar._profil_combo.count() == 4  # "Tümü" + 3 profil


def test_update_profil_listesi_selection_lost(search_bar):
    """Profil listesi güncellendiğinde eski seçim kaybolursa ne olur?"""
    # İlk profil seç
    search_bar._profil_combo.setCurrentText("SHS80X80X8")

    # Yeni liste ile güncelle (SHS80X80X8 yok)
    yeni_liste = ["IPE200", "IPE300"]
    search_bar.update_profil_listesi(yeni_liste)

    # "Tümü" seçilmeli
    assert search_bar.get_filters()["profil_filtre"] == "Tümü"


def test_debounce_prevents_multiple_signals(search_bar, qtbot):
    """Debounce mekanizması birden fazla sinyali engelliyor mu?"""
    signal_count = []

    def on_arama_degisti(text, filters):
        signal_count.append(1)

    search_bar.arama_degisti.connect(on_arama_degisti)

    # Hızlı metin değişiklikleri
    search_bar._search_input.setText("I")
    qtbot.wait(50)  # 50ms bekle (250ms'den az)
    search_bar._search_input.setText("IP")
    qtbot.wait(50)
    search_bar._search_input.setText("IPE")
    qtbot.wait(50)
    search_bar._search_input.setText("IPE2")

    # 250ms bekle
    qtbot.wait(300)

    # Sadece bir kez sinyal emit edilmeli
    assert len(signal_count) == 1


def test_get_filters_returns_correct_dict(search_bar):
    """get_filters() doğru formatta dict döndürüyor mu?"""
    filters = search_bar.get_filters()

    assert isinstance(filters, dict)
    assert "profil_filtre" in filters
    assert "siralama" in filters
    assert "siralama_yon" in filters
    assert filters["siralama_yon"] in ["asc", "desc"]
    assert filters["siralama"] in ["cinsi", "stok_boyu", "adet"]
