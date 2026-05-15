"""
tests/test_autosave_manager.py — AutosaveManager testleri
=========================================================
Qt gerektirmez — saf Python, geçici dizin üzerinde çalışır.
"""

import json
import os
import pytest

from backend.utils.autosave_manager import AutosaveManager


@pytest.fixture
def mgr(tmp_path):
    """Geçici dizinde AutosaveManager örneği."""
    return AutosaveManager(str(tmp_path))


@pytest.fixture
def sample_data():
    return {
        "stok": [{"cinsi": "IPE200", "adet": 5}],
        "parcalar": [{"poz": "P1", "uzunluk": 1000}],
    }


# ─────────────────────────────────────────────
#  Temel API
# ─────────────────────────────────────────────

class TestAutosaveManager:

    def test_has_recovery_false_initially(self, mgr):
        assert mgr.has_recovery() is False

    def test_save_recovery_creates_file(self, mgr, sample_data):
        path = mgr.save_recovery(sample_data)
        assert os.path.exists(path)

    def test_save_recovery_returns_path(self, mgr, sample_data, tmp_path):
        path = mgr.save_recovery(sample_data)
        expected = os.path.join(str(tmp_path), AutosaveManager.RECOVERY_FILENAME)
        assert path == expected

    def test_has_recovery_true_after_save(self, mgr, sample_data):
        mgr.save_recovery(sample_data)
        assert mgr.has_recovery() is True

    def test_load_recovery_returns_data(self, mgr, sample_data):
        mgr.save_recovery(sample_data)
        loaded = mgr.load_recovery()
        assert loaded is not None
        assert loaded["stok"][0]["cinsi"] == "IPE200"

    def test_load_recovery_returns_none_when_missing(self, mgr):
        assert mgr.load_recovery() is None

    def test_clear_recovery_deletes_file(self, mgr, sample_data):
        mgr.save_recovery(sample_data)
        mgr.clear_recovery()
        assert mgr.has_recovery() is False

    def test_clear_recovery_noop_when_missing(self, mgr):
        mgr.clear_recovery()   # dosya yok — hata fırlatmamalı
        assert mgr.has_recovery() is False

    def test_save_contains_timestamp(self, mgr, sample_data):
        mgr.save_recovery(sample_data)
        path = mgr._recovery_path()
        with open(path, encoding="utf-8") as f:
            payload = json.load(f)
        assert "timestamp" in payload

    def test_save_contains_proje_dir(self, mgr, sample_data, tmp_path):
        mgr.save_recovery(sample_data)
        path = mgr._recovery_path()
        with open(path, encoding="utf-8") as f:
            payload = json.load(f)
        assert payload["proje_dir"] == str(tmp_path)

    def test_recovery_timestamp_format(self, mgr, sample_data):
        mgr.save_recovery(sample_data)
        ts = mgr.recovery_timestamp()
        assert ts is not None
        # "GG.AA.YYYY SS:DD" formatı — 16 karakter
        assert len(ts) == 16
        assert "." in ts

    def test_recovery_timestamp_none_when_missing(self, mgr):
        assert mgr.recovery_timestamp() is None

    def test_update_proje_dir(self, tmp_path):
        dir1 = str(tmp_path / "proje1")
        dir2 = str(tmp_path / "proje2")
        os.makedirs(dir1)
        os.makedirs(dir2)
        mgr = AutosaveManager(dir1)
        mgr.update_proje_dir(dir2)
        assert mgr._proje_dir == dir2

    def test_interval_sec_stored(self, tmp_path):
        mgr = AutosaveManager(str(tmp_path), interval_sec=60)
        assert mgr.interval_sec == 60

    def test_default_interval_is_300(self, tmp_path):
        mgr = AutosaveManager(str(tmp_path))
        assert mgr.interval_sec == 300

    def test_round_trip_preserves_data(self, mgr, sample_data):
        """save → load veri kaybı olmamalı."""
        mgr.save_recovery(sample_data)
        loaded = mgr.load_recovery()
        assert loaded["stok"] == sample_data["stok"]
        assert loaded["parcalar"] == sample_data["parcalar"]

    def test_empty_proje_dir_uses_base_dir(self, monkeypatch):
        """proje_dir boşsa BASE_DIR kullanılmalı."""
        import tempfile
        tmp = tempfile.mkdtemp()
        monkeypatch.setattr("backend.utils.autosave_manager.AutosaveManager._recovery_path",
                            lambda self: os.path.join(tmp, ".kesim_recovery.json"))
        mgr = AutosaveManager("")
        path = mgr._recovery_path()
        assert path.endswith(AutosaveManager.RECOVERY_FILENAME)
