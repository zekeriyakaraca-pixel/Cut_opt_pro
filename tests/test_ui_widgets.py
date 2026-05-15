"""
UI Widget Kütüphanesi Testleri — frontend/widgets/
===================================================
Phase 5: Widget paketi import ve yapı testleri.

pytest ile çalıştırın:
    pytest tests/test_ui_widgets.py -v
"""

import sys
import pytest


# ═══════════════════════════════════════════════════════════════════════════
#  QApplication fixture
# ═══════════════════════════════════════════════════════════════════════════

@pytest.fixture(scope="session")
def qapp():
    """Test oturumu için tek QApplication örneği."""
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication(sys.argv)
    return app


# ═══════════════════════════════════════════════════════════════════════════
#  MODÜL IMPORT TESTLERİ
# ═══════════════════════════════════════════════════════════════════════════

class TestWidgetPackageImports:
    """Tüm widget alt-modülleri import edilebilmeli."""

    def test_styles_module_imports(self):
        from frontend.widgets.styles import APP_STYLE, TABLE_STYLE, _btn_hover
        assert APP_STYLE is not None
        assert TABLE_STYLE is not None
        assert callable(_btn_hover)

    def test_buttons_module_imports(self):
        from frontend.widgets.buttons import qt_btn, qt_icon_btn, qt_action_btn
        assert callable(qt_btn)
        assert callable(qt_icon_btn)
        assert callable(qt_action_btn)

    def test_tables_module_imports(self):
        from frontend.widgets.tables import (
            qt_table, table_item, ComboDelegate, stok_durumu_badge
        )
        assert callable(qt_table)
        assert callable(table_item)
        assert ComboDelegate is not None
        assert callable(stok_durumu_badge)

    def test_notifications_module_imports(self):
        from frontend.widgets.notifications import Toast, toast
        assert Toast is not None
        assert callable(toast)

    def test_selectors_module_imports(self):
        from frontend.widgets.selectors import StandartBoySecici
        assert StandartBoySecici is not None

    def test_top_level_package_imports(self):
        """Eski import yolu hala çalışmalı."""
        from frontend.widgets import (
            APP_STYLE, qt_btn, qt_table, table_item,
            ComboDelegate, stok_durumu_badge,
            Toast, toast, StandartBoySecici,
        )
        assert APP_STYLE is not None
        assert callable(qt_btn)
        assert callable(qt_table)


# ═══════════════════════════════════════════════════════════════════════════
#  STİL TESTLERİ
# ═══════════════════════════════════════════════════════════════════════════

class TestStyles:
    """Stil sabitleri ve yardımcılar doğru çalışmalı."""

    def test_app_style_is_string(self):
        from frontend.widgets.styles import APP_STYLE
        assert isinstance(APP_STYLE, str)
        assert len(APP_STYLE) > 100

    def test_table_style_is_string(self):
        from frontend.widgets.styles import TABLE_STYLE
        assert isinstance(TABLE_STYLE, str)
        assert "QTableWidget" in TABLE_STYLE

    def test_app_style_contains_qmainwindow(self):
        from frontend.widgets.styles import APP_STYLE
        assert "QMainWindow" in APP_STYLE

    def test_app_style_contains_qcombobox(self):
        from frontend.widgets.styles import APP_STYLE
        assert "QComboBox" in APP_STYLE

    def test_legacy_table_style_alias(self):
        """_TABLE_STYLE eski adı geriye uyumluluk için aynı nesneye işaret etmeli."""
        from frontend.widgets.styles import TABLE_STYLE, _TABLE_STYLE
        assert TABLE_STYLE is _TABLE_STYLE

    def test_btn_hover_returns_string(self, qapp):
        from frontend.widgets.styles import _btn_hover
        result = _btn_hover("#2d7dd2")
        assert isinstance(result, str)
        assert result.startswith("#")


# ═══════════════════════════════════════════════════════════════════════════
#  TABLO WIDGET TESTLERİ (Qt gerektirir)
# ═══════════════════════════════════════════════════════════════════════════

class TestTableWidgets:
    """Tablo widget fabrikaları doğru nesne üretmeli."""

    def test_table_item_str_value(self, qapp):
        from frontend.widgets.tables import table_item
        item = table_item("Test")
        assert item.text() == "Test"

    def test_table_item_int_value(self, qapp):
        from frontend.widgets.tables import table_item
        item = table_item(42)
        assert item.text() == "42"

    def test_table_item_none_value(self, qapp):
        from frontend.widgets.tables import table_item
        item = table_item(None)
        assert item.text() == ""

    def test_stok_durumu_badge_zero(self, qapp):
        from frontend.widgets.tables import stok_durumu_badge
        item = stok_durumu_badge(0)
        assert item.text() == "0"

    def test_stok_durumu_badge_low(self, qapp):
        from frontend.widgets.tables import stok_durumu_badge
        item = stok_durumu_badge(2)
        assert item.text() == "2"

    def test_stok_durumu_badge_ok(self, qapp):
        from frontend.widgets.tables import stok_durumu_badge
        item = stok_durumu_badge(10)
        assert item.text() == "10"

    def test_combo_delegate_instantiation(self, qapp):
        from frontend.widgets.tables import ComboDelegate
        from PySide6.QtWidgets import QWidget
        parent = QWidget()
        delegate = ComboDelegate(parent, ["A", "B", "C"])
        assert delegate is not None


# ═══════════════════════════════════════════════════════════════════════════
#  SEÇİCİ TESTLERİ
# ═══════════════════════════════════════════════════════════════════════════

class TestSelectors:
    """StandartBoySecici doğru çalışmalı."""

    def test_default_selection(self, qapp):
        from frontend.widgets.selectors import StandartBoySecici
        s = StandartBoySecici()
        assert s.secili_boy() == 6000

    def test_custom_default(self, qapp):
        from frontend.widgets.selectors import StandartBoySecici
        s = StandartBoySecici(varsayilan=12000)
        assert s.secili_boy() == 12000

    def test_set_secili_standard(self, qapp):
        from frontend.widgets.selectors import StandartBoySecici
        s = StandartBoySecici()
        s.set_secili(9000)
        assert s.secili_boy() == 9000

    def test_set_secili_custom(self, qapp):
        from frontend.widgets.selectors import StandartBoySecici
        s = StandartBoySecici()
        s.set_secili(11000)
        assert s.secili_boy() == 11000

    def test_profil_tipi_chs(self, qapp):
        from frontend.widgets.selectors import StandartBoySecici
        s = StandartBoySecici(profil_tipi="CHS")
        assert s.HAZIR_BOYLAR == [6000, 12000]

    def test_tip_boylar_dict_has_all_types(self):
        from frontend.widgets.selectors import StandartBoySecici
        for tip in ["PROFIL", "CHS", "L", "RHS", "LAMA", "CUBUK"]:
            assert tip in StandartBoySecici.TIP_BOYLAR
