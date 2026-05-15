"""
tests/test_command_service.py — CommandRecord ve QUndoCommand testleri
======================================================================
CommandRecord: Qt gerektirmez — saf Python testi.
QUndoCommand subclass'ları: PySide6 gerektirir, QApplication ile çalışır.
"""

import copy
import pytest

from backend.core.business.command_service import CommandRecord


# ─────────────────────────────────────────────
#  CommandRecord testleri (Qt-free)
# ─────────────────────────────────────────────

class TestCommandRecord:

    def test_basic_creation(self):
        rec = CommandRecord(operation="stok_ekle", before=None, after={"cinsi": "IPE200"})
        assert rec.operation == "stok_ekle"
        assert rec.after["cinsi"] == "IPE200"
        assert rec.before is None

    def test_timestamp_set_automatically(self):
        from datetime import datetime
        rec = CommandRecord(operation="test", before=None, after=None)
        assert isinstance(rec.timestamp, datetime)

    def test_description_default_empty(self):
        rec = CommandRecord(operation="stok_sil", before={}, after=None)
        assert rec.description == ""

    def test_after_is_deep_copied(self):
        original = {"cinsi": "IPE200", "adet": 5}
        rec = CommandRecord(operation="stok_ekle", before=None, after=original)
        original["adet"] = 99
        assert rec.after["adet"] == 5   # deep copy — orijinal değişim yansımamalı

    def test_before_is_deep_copied(self):
        original = {"cinsi": "HEA200", "adet": 3}
        rec = CommandRecord(operation="stok_guncelle", before=original, after={"adet": 7})
        original["adet"] = 0
        assert rec.before["adet"] == 3

    def test_summary_contains_operation(self):
        rec = CommandRecord(operation="parca_ekle", before=None, after=None,
                            description="IPE200 200mm")
        s = rec.summary()
        assert "parca_ekle" in s

    def test_repr_equals_summary(self):
        rec = CommandRecord(operation="stok_sil", before=[], after=None)
        assert repr(rec) == rec.summary()

    def test_primitive_before_not_deepcopied(self):
        """Primitive değerler (int, str) için deep copy gereksiz — aynı değer."""
        rec = CommandRecord(operation="stok_guncelle", before=42, after=100)
        assert rec.before == 42
        assert rec.after == 100


# ─────────────────────────────────────────────
#  QUndoCommand testleri (PySide6 gerektirir)
# ─────────────────────────────────────────────

@pytest.fixture
def qt_app():
    """QApplication singleton — testler için."""
    try:
        from PySide6.QtWidgets import QApplication
        import sys
        app = QApplication.instance() or QApplication(sys.argv)
        return app
    except ImportError:
        pytest.skip("PySide6 mevcut değil")


@pytest.fixture
def sample_data():
    return {
        "stok": [
            {"cinsi": "IPE200", "stok_boyu": 6000, "adet": 5,
             "kalite": "S235JR", "fiyat_m": 0.0, "tarih": "01.01.2026", "notlar": ""},
            {"cinsi": "HEA200", "stok_boyu": 9000, "adet": 2,
             "kalite": "S235JR", "fiyat_m": 0.0, "tarih": "01.01.2026", "notlar": ""},
        ],
        "parcalar": [
            {"poz": "P1", "cinsi": "IPE200", "uzunluk": 1000, "adet": 4, "kalite": "S235JR"},
        ],
    }


@pytest.fixture
def mock_signals(qt_app):
    """Test için bağımsız AppSignals örneği."""
    from frontend.state.signals import AppSignals
    return AppSignals()


class TestStokEkleCommand:

    def test_redo_appends_record(self, qt_app, sample_data, mock_signals):
        from frontend.commands import StokEkleCommand
        yeni = {"cinsi": "UPN200", "stok_boyu": 6000, "adet": 1,
                "kalite": "S235JR", "fiyat_m": 0.0, "tarih": "01.01.2026", "notlar": ""}
        cmd = StokEkleCommand(sample_data, yeni, mock_signals)
        cmd.redo()
        assert len(sample_data["stok"]) == 3
        assert sample_data["stok"][-1]["cinsi"] == "UPN200"

    def test_undo_removes_appended(self, qt_app, sample_data, mock_signals):
        from frontend.commands import StokEkleCommand
        yeni = {"cinsi": "UPN200", "stok_boyu": 6000, "adet": 1,
                "kalite": "S235JR", "fiyat_m": 0.0, "tarih": "01.01.2026", "notlar": ""}
        cmd = StokEkleCommand(sample_data, yeni, mock_signals)
        cmd.redo()
        cmd.undo()
        assert len(sample_data["stok"]) == 2
        assert all(s["cinsi"] != "UPN200" for s in sample_data["stok"])

    def test_redo_emits_signal(self, qt_app, sample_data, mock_signals):
        from frontend.commands import StokEkleCommand
        received = []
        mock_signals.stok_degisti.connect(lambda: received.append(True))
        yeni = {"cinsi": "UPN200", "stok_boyu": 6000, "adet": 1,
                "kalite": "S235JR", "fiyat_m": 0.0, "tarih": "01.01.2026", "notlar": ""}
        cmd = StokEkleCommand(sample_data, yeni, mock_signals)
        cmd.redo()
        assert len(received) == 1


class TestStokSilCommand:

    def test_redo_deletes_records(self, qt_app, sample_data, mock_signals):
        from frontend.commands import StokSilCommand
        cmd = StokSilCommand(sample_data, [0], mock_signals)
        cmd.redo()
        assert len(sample_data["stok"]) == 1
        assert sample_data["stok"][0]["cinsi"] == "HEA200"

    def test_undo_restores_records(self, qt_app, sample_data, mock_signals):
        from frontend.commands import StokSilCommand
        original_cinsi = sample_data["stok"][0]["cinsi"]
        cmd = StokSilCommand(sample_data, [0], mock_signals)
        cmd.redo()
        cmd.undo()
        assert len(sample_data["stok"]) == 2
        assert sample_data["stok"][0]["cinsi"] == original_cinsi

    def test_undo_preserves_order(self, qt_app, sample_data, mock_signals):
        from frontend.commands import StokSilCommand
        original = [s["cinsi"] for s in sample_data["stok"]]
        cmd = StokSilCommand(sample_data, [0, 1], mock_signals)
        cmd.redo()
        cmd.undo()
        assert [s["cinsi"] for s in sample_data["stok"]] == original


class TestStokGuncelleCommand:

    def test_redo_applies_new_value(self, qt_app, sample_data, mock_signals):
        from frontend.commands import StokGuncelleCommand
        cmd = StokGuncelleCommand(sample_data, 0, "adet", 5, 10, mock_signals)
        cmd.redo()
        assert sample_data["stok"][0]["adet"] == 10

    def test_undo_restores_old_value(self, qt_app, sample_data, mock_signals):
        from frontend.commands import StokGuncelleCommand
        cmd = StokGuncelleCommand(sample_data, 0, "adet", 5, 10, mock_signals)
        cmd.redo()
        cmd.undo()
        assert sample_data["stok"][0]["adet"] == 5


class TestParcaEkleCommand:

    def test_redo_appends_parca(self, qt_app, sample_data, mock_signals):
        from frontend.commands import ParcaEkleCommand
        yeni = {"poz": "P2", "cinsi": "IPE200", "uzunluk": 500, "adet": 2, "kalite": "S235JR"}
        cmd = ParcaEkleCommand(sample_data, yeni, mock_signals)
        cmd.redo()
        assert len(sample_data["parcalar"]) == 2

    def test_undo_removes_parca(self, qt_app, sample_data, mock_signals):
        from frontend.commands import ParcaEkleCommand
        yeni = {"poz": "P2", "cinsi": "IPE200", "uzunluk": 500, "adet": 2, "kalite": "S235JR"}
        cmd = ParcaEkleCommand(sample_data, yeni, mock_signals)
        cmd.redo()
        cmd.undo()
        assert len(sample_data["parcalar"]) == 1


class TestParcaSilCommand:

    def test_redo_deletes_parca(self, qt_app, sample_data, mock_signals):
        from frontend.commands import ParcaSilCommand
        cmd = ParcaSilCommand(sample_data, [0], mock_signals)
        cmd.redo()
        assert len(sample_data["parcalar"]) == 0

    def test_undo_restores_parca(self, qt_app, sample_data, mock_signals):
        from frontend.commands import ParcaSilCommand
        cmd = ParcaSilCommand(sample_data, [0], mock_signals)
        cmd.redo()
        cmd.undo()
        assert len(sample_data["parcalar"]) == 1
        assert sample_data["parcalar"][0]["poz"] == "P1"
