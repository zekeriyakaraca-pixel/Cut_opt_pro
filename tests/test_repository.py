"""
Test suite for DataRepository

Tests repository pattern implementation for data persistence.
"""

import json
import os
import tempfile
import pytest

from backend.core.data.repository import DataRepository, create_repository
from backend.core.data.models import ProjeData, StokItem, ParcaItem


class TestDataRepositoryCreation:
    """Test DataRepository instantiation"""

    def test_create_repository_with_path(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = DataRepository(tmpdir)
            assert repo.proje_dir == tmpdir
            assert repo.json_path == os.path.join(tmpdir, "stok_data.json")
            assert repo.excel_path == os.path.join(tmpdir, "stok.xlsx")

    def test_create_repository_factory(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = create_repository(tmpdir)
            assert isinstance(repo, DataRepository)
            assert repo.proje_dir == tmpdir


class TestDataRepositoryLoad:
    """Test data loading from JSON"""

    def test_load_empty_directory_returns_default(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = DataRepository(tmpdir)
            data = repo.load()
            assert isinstance(data, ProjeData)
            assert len(data.stok) == 0
            assert len(data.parcalar) == 0
            assert data.proje.proje_ismi == "Proje 1"

    def test_load_valid_json(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create test JSON file
            json_path = os.path.join(tmpdir, "stok_data.json")
            test_data = {
                "stok": [
                    {"cinsi": "IPE200", "stok_boyu": 6000, "adet": 10,
                     "kalite": "S235JR", "tarih": "01.01.2026", "notlar": "", "fiyat_m": 0.0}
                ],
                "parcalar": [
                    {"cinsi": "IPE200", "poz": "A1", "uzunluk": 2500, "adet": 5, "kalite": "S235JR"}
                ],
                "proje": {"proje_ismi": "Test Proje", "firma_ismi": "", "yuklenici_firma": "", "hazirlayan": ""},
                "ayarlar": {"fire_payi": 3}
            }
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(test_data, f)

            repo = DataRepository(tmpdir)
            data = repo.load()
            assert len(data.stok) == 1
            assert len(data.parcalar) == 1
            assert data.proje.proje_ismi == "Test Proje"
            assert data.stok[0].cinsi == "IPE200"

    def test_load_corrupt_json_returns_default(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            json_path = os.path.join(tmpdir, "stok_data.json")
            with open(json_path, "w", encoding="utf-8") as f:
                f.write("{invalid json")

            repo = DataRepository(tmpdir)
            data = repo.load()
            # Should return default data without crashing
            assert isinstance(data, ProjeData)
            assert len(data.stok) == 0


class TestDataRepositorySave:
    """Test data saving to JSON"""

    def test_save_creates_json_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = DataRepository(tmpdir)
            proje_data = ProjeData()
            proje_data.proje.proje_ismi = "Saved Project"

            repo.save(proje_data)

            assert os.path.exists(repo.json_path)

            # Verify content
            with open(repo.json_path, encoding="utf-8") as f:
                data = json.load(f)
            assert data["proje"]["proje_ismi"] == "Saved Project"

    def test_save_overwrites_existing(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = DataRepository(tmpdir)

            # First save
            data1 = ProjeData()
            data1.proje.proje_ismi = "Version 1"
            repo.save(data1)

            # Second save (overwrite)
            data2 = ProjeData()
            data2.proje.proje_ismi = "Version 2"
            repo.save(data2)

            # Verify overwrite
            loaded = repo.load()
            assert loaded.proje.proje_ismi == "Version 2"

    def test_save_with_stok_and_parcalar(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = DataRepository(tmpdir)
            proje_data = ProjeData()

            proje_data.stok.append(StokItem(cinsi="IPE200", stok_boyu=6000, adet=10))
            proje_data.parcalar.append(ParcaItem(cinsi="IPE200", poz="A1", uzunluk=2500, adet=5))

            repo.save(proje_data)

            # Reload and verify
            loaded = repo.load()
            assert len(loaded.stok) == 1
            assert len(loaded.parcalar) == 1
            assert loaded.stok[0].cinsi == "IPE200"
            assert loaded.parcalar[0].poz == "A1"


class TestDataRepositorySync:
    """Test sync (JSON + Excel)"""

    def test_sync_creates_both_files(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = DataRepository(tmpdir)
            proje_data = ProjeData()
            proje_data.stok.append(StokItem(cinsi="IPE200", stok_boyu=6000, adet=10))

            repo.sync(proje_data)

            assert os.path.exists(repo.json_path)
            assert os.path.exists(repo.excel_path)


class TestDataRepositoryHelpers:
    """Test helper methods"""

    def test_exists_returns_true_when_file_exists(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = DataRepository(tmpdir)
            proje_data = ProjeData()
            repo.save(proje_data)

            assert repo.exists() is True

    def test_exists_returns_false_when_file_missing(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = DataRepository(tmpdir)
            assert repo.exists() is False

    def test_is_empty_returns_true_for_empty_data(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = DataRepository(tmpdir)
            proje_data = ProjeData()
            repo.save(proje_data)

            assert repo.is_empty() is True

    def test_is_empty_returns_false_with_stok(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = DataRepository(tmpdir)
            proje_data = ProjeData()
            proje_data.stok.append(StokItem(cinsi="IPE200", stok_boyu=6000, adet=10))
            repo.save(proje_data)

            assert repo.is_empty() is False
