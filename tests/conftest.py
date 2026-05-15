import pytest

@pytest.fixture(scope="session")
def qt_app():
    """
    Session-scoped QApplication instance for testing Qt components
    without creating multiple event loops.
    """
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app

@pytest.fixture
def temp_proje_dir(tmp_path):
    """
    Boş stok_data.json içeren geçici proje dizini.
    """
    (tmp_path / "stok_data.json").write_text('{"stok":[],"parcalar":[],"proje":{}}', encoding='utf-8')
    return str(tmp_path)

@pytest.fixture
def mock_app_data():
    """
    Controllers run on a shared app_data dictionary.
    This provides a fresh dictionary for each test.
    """
    return {
        "stok": [
            {"cinsi": "IPE200", "stok_boyu": 6000, "adet": 10, "kalite": "S235JR", "fiyat_m": 45.0, "tarih": "01.01.2026", "notlar": ""},
            {"cinsi": "HEA100", "stok_boyu": 12000, "adet": 5, "kalite": "S275JR", "fiyat_m": 60.0, "tarih": "02.01.2026", "notlar": "Özel"}
        ],
        "parcalar": [
            {"poz": "P1", "cinsi": "IPE200", "uzunluk": 2500, "adet": 4, "kalite": "S235JR"},
            {"poz": "P2", "cinsi": "HEA100", "uzunluk": 3000, "adet": 2, "kalite": "S275JR"}
        ],
        "proje": {
            "proje_ismi": "Test Projesi"
        }
    }
