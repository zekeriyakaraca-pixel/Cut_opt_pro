"""
tests/test_theme_manager.py — ThemeManager testleri
====================================================
Qt gerektirmez — saf Python, geçici config dosyası üzerinde çalışır.
"""

import json
import os
import tempfile
import pytest

from backend.utils.theme_manager import ThemeManager
from backend.config import RENKLER, LIGHT_RENKLER


# ─────────────────────────────────────────────
#  Fixture
# ─────────────────────────────────────────────

@pytest.fixture
def tmp_config(tmp_path, monkeypatch):
    """
    Geçici bir app_config.json oluşturur ve ThemeManager'ı
    bu dosyaya yönlendirir.
    """
    config_file = tmp_path / "app_config.json"
    config_file.write_text('{"aktif_proje": ""}', encoding="utf-8")

    monkeypatch.setattr(
        "backend.utils.theme_manager.APP_CONFIG_FILE",
        str(config_file),
    )
    return config_file


# ─────────────────────────────────────────────
#  ThemeManager testleri
# ─────────────────────────────────────────────

class TestThemeManager:

    def test_default_theme_is_dark(self, tmp_config):
        """Config'de tema yoksa varsayılan 'dark' olmalı."""
        tmp_config.write_text('{}', encoding="utf-8")
        tm = ThemeManager()
        assert tm.get_active_theme() == "dark"

    def test_loads_dark_from_config(self, tmp_config):
        """Config'deki 'dark' değeri doğru okunmalı."""
        tmp_config.write_text('{"tema": "dark"}', encoding="utf-8")
        tm = ThemeManager()
        assert tm.get_active_theme() == "dark"

    def test_loads_light_from_config(self, tmp_config):
        """Config'deki 'light' değeri doğru okunmalı."""
        tmp_config.write_text('{"tema": "light"}', encoding="utf-8")
        tm = ThemeManager()
        assert tm.get_active_theme() == "light"

    def test_invalid_theme_in_config_falls_back_to_dark(self, tmp_config):
        """Geçersiz tema değeri olduğunda 'dark' kullanılmalı."""
        tmp_config.write_text('{"tema": "purple"}', encoding="utf-8")
        tm = ThemeManager()
        assert tm.get_active_theme() == "dark"

    def test_set_theme_changes_active(self, tmp_config):
        """set_theme() aktif temayı değiştirmeli."""
        tm = ThemeManager()
        tm.set_theme("light")
        assert tm.get_active_theme() == "light"

    def test_set_theme_persists_to_config(self, tmp_config):
        """set_theme() değişikliği config dosyasına yazmalı."""
        tm = ThemeManager()
        tm.set_theme("light")

        with open(str(tmp_config), encoding="utf-8") as f:
            data = json.load(f)
        assert data["tema"] == "light"

    def test_set_theme_preserves_other_keys(self, tmp_config):
        """set_theme() diğer config anahtarlarını silmemeli."""
        tmp_config.write_text(
            '{"aktif_proje": "/projeler/test", "tema": "dark"}',
            encoding="utf-8"
        )
        tm = ThemeManager()
        tm.set_theme("light")

        with open(str(tmp_config), encoding="utf-8") as f:
            data = json.load(f)
        assert data["aktif_proje"] == "/projeler/test"
        assert data["tema"] == "light"

    def test_set_invalid_theme_raises_valueerror(self, tmp_config):
        """Desteklenmeyen tema adı ValueError fırlatmalı."""
        tm = ThemeManager()
        with pytest.raises(ValueError, match="Desteklenmeyen tema"):
            tm.set_theme("red")

    def test_get_colors_dark_returns_renkler(self, tmp_config):
        """Dark temada get_colors() RENKLER'i döndürmeli."""
        tmp_config.write_text('{"tema": "dark"}', encoding="utf-8")
        tm = ThemeManager()
        assert tm.get_colors() is RENKLER

    def test_get_colors_light_returns_light_renkler(self, tmp_config):
        """Light temada get_colors() LIGHT_RENKLER'i döndürmeli."""
        tmp_config.write_text('{"tema": "light"}', encoding="utf-8")
        tm = ThemeManager()
        assert tm.get_colors() is LIGHT_RENKLER

    def test_get_colors_after_set_theme(self, tmp_config):
        """set_theme() sonrası get_colors() yeni temayı yansıtmalı."""
        tm = ThemeManager()
        assert tm.get_colors() is RENKLER  # dark
        tm.set_theme("light")
        assert tm.get_colors() is LIGHT_RENKLER

    def test_missing_config_file_defaults_to_dark(self, tmp_path, monkeypatch):
        """Config dosyası yoksa 'dark' kullanılmalı."""
        missing = str(tmp_path / "nonexistent.json")
        monkeypatch.setattr("backend.utils.theme_manager.APP_CONFIG_FILE", missing)
        tm = ThemeManager()
        assert tm.get_active_theme() == "dark"

    def test_round_trip_dark_light_dark(self, tmp_config):
        """dark → light → dark geçişi tutarlı olmalı."""
        tm = ThemeManager()
        assert tm.get_active_theme() == "dark"
        tm.set_theme("light")
        assert tm.get_active_theme() == "light"
        tm.set_theme("dark")
        assert tm.get_active_theme() == "dark"


# ─────────────────────────────────────────────
#  LIGHT_RENKLER içerik kontrolü
# ─────────────────────────────────────────────

class TestLightRenkler:

    def test_light_renkler_has_all_required_keys(self):
        """LIGHT_RENKLER, RENKLER ile aynı anahtarlara sahip olmalı."""
        assert set(LIGHT_RENKLER.keys()) == set(RENKLER.keys())

    def test_light_renkler_values_are_strings(self):
        """LIGHT_RENKLER değerleri hex renk string'i olmalı."""
        for key, val in LIGHT_RENKLER.items():
            assert isinstance(val, str), f"'{key}' değeri string değil"
            assert val.startswith("#"), f"'{key}' '#' ile başlamıyor: {val}"

    def test_light_and_dark_differ(self):
        """Light ve dark tema en az bir renkte farklı olmalı."""
        assert any(LIGHT_RENKLER[k] != RENKLER[k] for k in RENKLER)
