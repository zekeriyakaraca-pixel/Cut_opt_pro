"""
File Operations Testleri - backend/utils/file_operations.py

pytest ile çalıştırın:
    pytest tests/test_file_operations.py -v
"""

import pytest
import tempfile
import os
import json
from backend.utils.file_operations import (
    safe_json_write,
    safe_json_read,
    ensure_dir,
    backup_file,
    file_exists_and_readable
)


class TestSafeJsonWrite:
    """safe_json_write() fonksiyonu testleri."""

    def test_write_and_read_json(self):
        """JSON yazılıp okunabilmeli."""
        with tempfile.NamedTemporaryFile(delete=False, suffix=".json") as tmp:
            tmp_path = tmp.name

        try:
            data = {"test": "veri", "sayı": 42}
            safe_json_write(tmp_path, data)

            # Oku
            with open(tmp_path, encoding="utf-8") as f:
                loaded = json.load(f)

            assert loaded == data
        finally:
            os.unlink(tmp_path)

    def test_write_creates_directory(self):
        """Dizin otomatik oluşturulmalı."""
        tmp_dir = tempfile.mkdtemp()
        nested_path = os.path.join(tmp_dir, "nested", "dir", "file.json")

        try:
            safe_json_write(nested_path, {"test": True})
            assert os.path.exists(nested_path)
        finally:
            import shutil
            shutil.rmtree(tmp_dir)


class TestSafeJsonRead:
    """safe_json_read() fonksiyonu testleri."""

    def test_read_existing_file(self):
        """Var olan dosya okunmalı."""
        with tempfile.NamedTemporaryFile(delete=False, suffix=".json", mode="w") as tmp:
            json.dump({"test": True}, tmp)
            tmp_path = tmp.name

        try:
            data = safe_json_read(tmp_path)
            assert data == {"test": True}
        finally:
            os.unlink(tmp_path)

    def test_read_nonexistent_file_returns_default(self):
        """Var olmayan dosya için default dönmeli."""
        data = safe_json_read("nonexistent_file_xyz.json", default={"empty": True})
        assert data == {"empty": True}

    def test_read_corrupt_file_returns_default(self):
        """Bozuk JSON için default dönmeli."""
        with tempfile.NamedTemporaryFile(delete=False, mode="w") as tmp:
            tmp.write("CORRUPT JSON{{{")
            tmp_path = tmp.name

        try:
            data = safe_json_read(tmp_path, default={"error": True})
            assert data == {"error": True}
        finally:
            os.unlink(tmp_path)


class TestEnsureDir:
    """ensure_dir() fonksiyonu testleri."""

    def test_create_directory(self):
        """Dizin oluşturulmalı."""
        tmp_dir = tempfile.mkdtemp()
        new_dir = os.path.join(tmp_dir, "test", "nested")

        try:
            ensure_dir(new_dir)
            assert os.path.isdir(new_dir)
        finally:
            import shutil
            shutil.rmtree(tmp_dir)

    def test_existing_directory_no_error(self):
        """Var olan dizin için hata olmama."""
        tmp_dir = tempfile.mkdtemp()

        try:
            ensure_dir(tmp_dir)  # Hata fırlatmamalı
            assert os.path.isdir(tmp_dir)
        finally:
            import shutil
            shutil.rmtree(tmp_dir)


class TestBackupFile:
    """backup_file() fonksiyonu testleri."""

    def test_backup_creates_copy(self):
        """Backup dosya kopyası oluşturmalı."""
        with tempfile.NamedTemporaryFile(delete=False, mode="w") as tmp:
            tmp.write("test data")
            tmp_path = tmp.name

        backup_dir = tempfile.mkdtemp()

        try:
            backup_path = backup_file(tmp_path, backup_dir)
            assert backup_path is not None
            assert os.path.exists(backup_path)
            assert backup_path != tmp_path
        finally:
            os.unlink(tmp_path)
            import shutil
            shutil.rmtree(backup_dir)

    def test_backup_nonexistent_returns_none(self):
        """Var olmayan dosya için None dönmeli."""
        result = backup_file("nonexistent_file.txt", tempfile.gettempdir())
        assert result is None


class TestFileExistsAndReadable:
    """file_exists_and_readable() fonksiyonu testleri."""

    def test_existing_file_returns_true(self):
        """Var olan dosya True dönmeli."""
        with tempfile.NamedTemporaryFile(delete=False) as tmp:
            tmp_path = tmp.name

        try:
            assert file_exists_and_readable(tmp_path) is True
        finally:
            os.unlink(tmp_path)

    def test_nonexistent_file_returns_false(self):
        """Var olmayan dosya False dönmeli."""
        assert file_exists_and_readable("nonexistent_file_xyz.txt") is False
