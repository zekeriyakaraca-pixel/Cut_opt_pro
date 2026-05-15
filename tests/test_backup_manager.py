"""
Test suite for BackupManager

Tests backup creation, listing, restoration, and cleanup.
"""

import json
import os
import tempfile
import pytest

from backend.utils.backup_manager import BackupManager


class TestBackupManagerCreation:
    """Test BackupManager instantiation"""

    def test_create_manager_with_defaults(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = BackupManager(tmpdir)
            assert manager.proje_dir == tmpdir
            assert manager.backup_dir == os.path.join(tmpdir, "yedekler")

    def test_create_manager_with_custom_backup_dir(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            custom_backup = os.path.join(tmpdir, "my_backups")
            manager = BackupManager(tmpdir, backup_dir=custom_backup)
            assert manager.backup_dir == custom_backup


class TestCreateBackup:
    """Test backup creation"""

    def test_create_backup_with_no_data_returns_none(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = BackupManager(tmpdir)
            result = manager.create_backup("test")
            assert result is None  # No data to backup

    def test_create_backup_with_empty_data_returns_none(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create empty JSON file
            json_path = os.path.join(tmpdir, "stok_data.json")
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump({"stok": [], "parcalar": []}, f)

            manager = BackupManager(tmpdir)
            result = manager.create_backup("test")
            assert result is None  # Empty data

    def test_create_backup_success(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create valid data file
            json_path = os.path.join(tmpdir, "stok_data.json")
            test_data = {
                "stok": [{"cinsi": "IPE200", "stok_boyu": 6000, "adet": 10}],
                "parcalar": [],
                "proje": {"proje_ismi": "Test Proje"}
            }
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(test_data, f)

            manager = BackupManager(tmpdir)
            backup_name = manager.create_backup("manuel")

            assert backup_name is not None
            assert "manuel" in backup_name
            assert os.path.exists(os.path.join(manager.backup_dir, backup_name))

    def test_create_backup_includes_meta_json(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            json_path = os.path.join(tmpdir, "stok_data.json")
            test_data = {
                "stok": [{"cinsi": "IPE200", "stok_boyu": 6000, "adet": 10}],
                "parcalar": [],
                "proje": {"proje_ismi": "Test Proje"}
            }
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(test_data, f)

            manager = BackupManager(tmpdir)
            backup_name = manager.create_backup("test")

            meta_path = os.path.join(manager.backup_dir, backup_name, "meta.json")
            assert os.path.exists(meta_path)

            with open(meta_path, encoding="utf-8") as f:
                meta = json.load(f)
            assert meta["etiket"] == "test"
            assert meta["stok_sayisi"] == 1


class TestListBackups:
    """Test backup listing"""

    def test_list_backups_empty_directory(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = BackupManager(tmpdir)
            backups = manager.list_backups()
            assert backups == []

    def test_list_backups_returns_sorted(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create test data
            json_path = os.path.join(tmpdir, "stok_data.json")
            test_data = {
                "stok": [{"cinsi": "IPE200", "stok_boyu": 6000, "adet": 10}],
                "parcalar": [],
                "proje": {"proje_ismi": "Test"}
            }
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(test_data, f)

            manager = BackupManager(tmpdir)
            backup1 = manager.create_backup("first")
            backup2 = manager.create_backup("second")

            backups = manager.list_backups()
            assert len(backups) == 2
            # Should be sorted newest first
            assert backups[0]["klasor"] == backup2
            assert backups[1]["klasor"] == backup1

    def test_list_backups_includes_meta_data(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            json_path = os.path.join(tmpdir, "stok_data.json")
            test_data = {
                "stok": [{"cinsi": "IPE200", "stok_boyu": 6000, "adet": 10}],
                "parcalar": [],
                "proje": {"proje_ismi": "Test Proje"}
            }
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(test_data, f)

            manager = BackupManager(tmpdir)
            manager.create_backup("test")

            backups = manager.list_backups()
            assert len(backups) == 1
            assert backups[0]["etiket"] == "test"
            assert backups[0]["proje_ismi"] == "Test Proje"


class TestRestoreBackup:
    """Test backup restoration"""

    def test_restore_backup_missing_file_raises_error(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = BackupManager(tmpdir)
            with pytest.raises(FileNotFoundError):
                manager.restore_backup(os.path.join(tmpdir, "nonexistent"))

    def test_restore_backup_success(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create and backup data
            json_path = os.path.join(tmpdir, "stok_data.json")
            original_data = {
                "stok": [{"cinsi": "IPE200", "stok_boyu": 6000, "adet": 10}],
                "parcalar": [],
                "proje": {"proje_ismi": "Original"}
            }
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(original_data, f)

            manager = BackupManager(tmpdir)
            backup_name = manager.create_backup("test")

            # Restore
            backups = manager.list_backups()
            restored_data = manager.restore_backup(backups[0]["klasor_yolu"])

            assert restored_data["proje"]["proje_ismi"] == "Original"
            assert len(restored_data["stok"]) == 1


class TestCleanupOldBackups:
    """Test automatic cleanup of old backups"""

    def test_cleanup_keeps_max_backups(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            json_path = os.path.join(tmpdir, "stok_data.json")
            test_data = {
                "stok": [{"cinsi": "IPE200", "stok_boyu": 6000, "adet": 10}],
                "parcalar": [],
                "proje": {"proje_ismi": "Test"}
            }
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(test_data, f)

            # Create manager with max_backups=3
            manager = BackupManager(tmpdir, max_backups=3)

            # Create 5 backups
            for i in range(5):
                manager.create_backup(f"backup_{i}")

            # Should only keep 3 newest
            backups = manager.list_backups()
            assert len(backups) == 3


class TestDeleteBackup:
    """Test manual backup deletion"""

    def test_delete_backup_success(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            json_path = os.path.join(tmpdir, "stok_data.json")
            test_data = {
                "stok": [{"cinsi": "IPE200", "stok_boyu": 6000, "adet": 10}],
                "parcalar": [],
                "proje": {"proje_ismi": "Test"}
            }
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(test_data, f)

            manager = BackupManager(tmpdir)
            backup_name = manager.create_backup("test")

            backups_before = manager.list_backups()
            assert len(backups_before) == 1

            manager.delete_backup(backups_before[0]["klasor_yolu"])

            backups_after = manager.list_backups()
            assert len(backups_after) == 0


class TestGetBackupSize:
    """Test backup size calculation"""

    def test_get_backup_size(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            json_path = os.path.join(tmpdir, "stok_data.json")
            test_data = {
                "stok": [{"cinsi": "IPE200", "stok_boyu": 6000, "adet": 10}],
                "parcalar": [],
                "proje": {"proje_ismi": "Test"}
            }
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(test_data, f)

            manager = BackupManager(tmpdir)
            backup_name = manager.create_backup("test")

            backups = manager.list_backups()
            size = manager.get_backup_size(backups[0]["klasor_yolu"])

            assert size > 0  # Should have some size
