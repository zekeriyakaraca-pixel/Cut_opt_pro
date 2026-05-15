"""
UI Durum Yönetimi Testleri — frontend/state/
=============================================
Phase 5: AppState ve AppSignals testleri.

AppState saf Python (Qt gerektirmez) — direkt test edilebilir.
AppSignals QObject — QApplication gerektirir.

pytest ile çalıştırın:
    pytest tests/test_ui_state.py -v
"""

import pytest
import sys


# ═══════════════════════════════════════════════════════════════════════════
#  APPSTATE IMPORT
# ═══════════════════════════════════════════════════════════════════════════

class TestAppStateImport:
    """AppState modülü doğru import edilebilmeli."""

    def test_import_app_state(self):
        from frontend.state.app_state import AppState
        assert AppState is not None

    def test_import_from_state_package(self):
        from frontend.state import AppState
        assert AppState is not None

    def test_import_signals_module(self):
        from frontend.state import AppSignals, get_signals
        assert AppSignals is not None
        assert get_signals is not None


# ═══════════════════════════════════════════════════════════════════════════
#  APPSTATE TEMEL DAVRANIS
# ═══════════════════════════════════════════════════════════════════════════

class TestAppStateDefaults:
    """AppState varsayılan değerleri doğru olmalı."""

    def test_default_proje_dir_empty(self):
        from frontend.state.app_state import AppState
        state = AppState()
        assert state.proje_dir == ""

    def test_default_proje_adi_empty(self):
        from frontend.state.app_state import AppState
        state = AppState()
        assert state.proje_adi == ""

    def test_default_data_empty_dict(self):
        from frontend.state.app_state import AppState
        state = AppState()
        assert state.data == {}

    def test_default_son_sonuclar_empty(self):
        from frontend.state.app_state import AppState
        state = AppState()
        assert state.son_sonuclar == {}

    def test_default_hafiza_empty(self):
        from frontend.state.app_state import AppState
        state = AppState()
        assert state.hafiza == {}

    def test_default_aktif_sayfa(self):
        from frontend.state.app_state import AppState
        state = AppState()
        assert state.aktif_sayfa == "stok"

    def test_is_loaded_false_by_default(self):
        from frontend.state.app_state import AppState
        state = AppState()
        assert state.is_loaded is False

    def test_has_results_false_by_default(self):
        from frontend.state.app_state import AppState
        state = AppState()
        assert state.has_results is False

    def test_has_memory_false_by_default(self):
        from frontend.state.app_state import AppState
        state = AppState()
        assert state.has_memory is False


# ═══════════════════════════════════════════════════════════════════════════
#  APPSTATE VERİ ERİŞİMİ
# ═══════════════════════════════════════════════════════════════════════════

class TestAppStateDataAccess:
    """AppState veri erişim yardımcıları doğru çalışmalı."""

    def _make_state(self):
        from frontend.state.app_state import AppState
        state = AppState()
        state.data = {
            "stok": [{"cinsi": "IPE200", "adet": 5}],
            "parcalar": [{"poz_no": "A1", "cinsi": "IPE200"}],
            "proje": {"proje_ismi": "Test Projesi", "firma_ismi": "Test Firma"},
        }
        return state

    def test_get_stok_returns_list(self):
        state = self._make_state()
        stok = state.get_stok()
        assert isinstance(stok, list)
        assert len(stok) == 1

    def test_get_parcalar_returns_list(self):
        state = self._make_state()
        parcalar = state.get_parcalar()
        assert isinstance(parcalar, list)
        assert len(parcalar) == 1

    def test_get_proje_bilgileri(self):
        state = self._make_state()
        proje = state.get_proje_bilgileri()
        assert proje["proje_ismi"] == "Test Projesi"

    def test_get_proje_ismi(self):
        state = self._make_state()
        assert state.get_proje_ismi() == "Test Projesi"

    def test_get_firma_ismi(self):
        state = self._make_state()
        assert state.get_firma_ismi() == "Test Firma"

    def test_get_stok_empty_when_no_data(self):
        from frontend.state.app_state import AppState
        state = AppState()
        assert state.get_stok() == []

    def test_get_parcalar_empty_when_no_data(self):
        from frontend.state.app_state import AppState
        state = AppState()
        assert state.get_parcalar() == []


# ═══════════════════════════════════════════════════════════════════════════
#  APPSTATE DURUM DEĞİŞİKLİKLERİ
# ═══════════════════════════════════════════════════════════════════════════

class TestAppStateTransitions:
    """AppState durum geçişleri doğru çalışmalı."""

    def test_load_project(self):
        from frontend.state.app_state import AppState
        state = AppState()
        state.load_project("/projeler/test", "Test Projesi", {"stok": []})
        assert state.is_loaded is True
        assert state.proje_dir == "/projeler/test"
        assert state.proje_adi == "Test Projesi"

    def test_load_project_resets_session(self):
        from frontend.state.app_state import AppState
        state = AppState()
        state.son_sonuclar = {"IPE200": []}
        state.hafiza = {"IPE200": {}}
        state.load_project("/projeler/yeni", "Yeni Proje", {})
        assert state.son_sonuclar == {}
        assert state.hafiza == {}

    def test_unload_project(self):
        from frontend.state.app_state import AppState
        state = AppState()
        state.load_project("/projeler/test", "Test", {})
        state.unload_project()
        assert state.is_loaded is False
        assert state.proje_dir == ""
        assert state.proje_adi == ""

    def test_reset_session(self):
        from frontend.state.app_state import AppState
        state = AppState()
        state.son_sonuclar = {"IPE200": []}
        state.hafiza = {"IPE200": {}}
        state.reset_session()
        assert state.son_sonuclar == {}
        assert state.hafiza == {}

    def test_has_results_after_set(self):
        from frontend.state.app_state import AppState
        state = AppState()
        state.son_sonuclar = {"IPE200": [{"stok_boyu": 6000}]}
        assert state.has_results is True

    def test_has_memory_after_set(self):
        from frontend.state.app_state import AppState
        state = AppState()
        state.hafiza = {"IPE200": {"sonuc": []}}
        assert state.has_memory is True

    def test_summary_returns_string(self):
        from frontend.state.app_state import AppState
        state = AppState()
        s = state.summary()
        assert isinstance(s, str)
        assert "AppState" in s

    def test_repr_contains_state_info(self):
        from frontend.state.app_state import AppState
        state = AppState()
        state.proje_adi = "Test"
        r = repr(state)
        assert "Test" in r


# ═══════════════════════════════════════════════════════════════════════════
#  APPSIGNALS (QApplication gerektirir)
# ═══════════════════════════════════════════════════════════════════════════

class TestAppSignals:
    """AppSignals doğru import ve instantiate edilebilmeli."""

    @classmethod
    def setup_class(cls):
        """QApplication örneği oluştur."""
        from PySide6.QtWidgets import QApplication
        cls._app = QApplication.instance() or QApplication(sys.argv)

    def test_appsignals_import(self):
        from frontend.state.signals import AppSignals
        assert AppSignals is not None

    def test_appsignals_instantiate(self):
        from frontend.state.signals import AppSignals
        sigs = AppSignals()
        assert sigs is not None

    def test_appsignals_has_required_signals(self):
        from frontend.state.signals import AppSignals
        sigs = AppSignals()
        assert hasattr(sigs, "stok_degisti")
        assert hasattr(sigs, "parca_degisti")
        assert hasattr(sigs, "proje_degisti")
        assert hasattr(sigs, "optimizasyon_tamamlandi")
        assert hasattr(sigs, "optimizasyon_hatasi")
        assert hasattr(sigs, "sayfa_degisti")
        assert hasattr(sigs, "bildirim")

    def test_get_signals_singleton(self):
        from frontend.state.signals import get_signals, reset_signals
        reset_signals()
        s1 = get_signals()
        s2 = get_signals()
        assert s1 is s2

    def test_reset_signals(self):
        from frontend.state.signals import get_signals, reset_signals
        reset_signals()
        s1 = get_signals()
        reset_signals()
        s2 = get_signals()
        assert s1 is not s2

    def test_signal_connect_and_emit(self):
        from frontend.state.signals import AppSignals
        sigs = AppSignals()
        received = []
        sigs.stok_degisti.connect(lambda: received.append(True))
        sigs.stok_degisti.emit()
        assert received == [True]

    def test_bildirim_signal_with_args(self):
        from frontend.state.signals import AppSignals
        sigs = AppSignals()
        received = []
        sigs.bildirim.connect(lambda m, t: received.append((m, t)))
        sigs.bildirim.emit("Test mesaj", "success")
        assert received == [("Test mesaj", "success")]
