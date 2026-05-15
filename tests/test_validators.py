"""
Validator Testleri - backend/core/data/validators.py

pytest ile çalıştırın:
    pytest tests/test_validators.py -v
"""

import pytest
from backend.core.data.models import StokItem, ParcaItem, ProjeData
from backend.core.data.validators import (
    validate_stok,
    validate_parca,
    validate_proje_data,
    check_stock_part_compatibility
)


class TestValidateStok:
    """validate_stok() fonksiyonu testleri."""

    def test_valid_stok_no_errors(self):
        """Geçerli stok için hata dönmemeli."""
        stok = StokItem(cinsi="IPE200", stok_boyu=6000, adet=10)
        errors = validate_stok(stok)
        assert len(errors) == 0

    def test_stok_boyu_too_small(self):
        """Çok küçük stok boyu hata vermeli."""
        stok = StokItem(cinsi="IPE200", stok_boyu=50, adet=10)
        errors = validate_stok(stok)
        assert len(errors) > 0
        assert any("en az" in e for e in errors)

    def test_stok_boyu_too_large(self):
        """Çok büyük stok boyu hata vermeli."""
        # StokItem __post_init__ zaten ValueError fırlatır
        with pytest.raises(ValueError, match="Stok boyu çok büyük"):
            StokItem(cinsi="IPE200", stok_boyu=25000, adet=10)

    def test_adet_too_large(self):
        """Çok büyük adet hata vermeli."""
        stok = StokItem(cinsi="IPE200", stok_boyu=6000, adet=99999)
        errors = validate_stok(stok)
        assert len(errors) > 0


class TestValidateParca:
    """validate_parca() fonksiyonu testleri."""

    def test_valid_parca_no_errors(self):
        """Geçerli parça için hata dönmemeli."""
        parca = ParcaItem(cinsi="IPE200", poz="A1", uzunluk=2500, adet=8)
        errors = validate_parca(parca)
        assert len(errors) == 0

    def test_uzunluk_greater_than_stok(self):
        """Stok boyundan büyük parça hata vermeli."""
        parca = ParcaItem(cinsi="IPE200", poz="A1", uzunluk=7000, adet=8)
        stok_boylari = {"IPE200": 6000}

        errors = validate_parca(parca, stok_boylari=stok_boylari)
        assert len(errors) > 0
        assert any("stok boyundan" in e for e in errors)

    def test_duplicate_poz(self):
        """Tekrarlayan poz hata vermeli."""
        parca1 = ParcaItem(cinsi="IPE200", poz="A1", uzunluk=2500, adet=8)
        parca2 = ParcaItem(cinsi="IPE200", poz="A1", uzunluk=3000, adet=5)

        errors = validate_parca(parca2, mevcut_parcalar=[parca1])
        assert len(errors) > 0
        assert any("zaten mevcut" in e for e in errors)


class TestValidateProjeData:
    """validate_proje_data() fonksiyonu testleri."""

    def test_valid_proje_data(self):
        """Geçerli proje verisi için hata dönmemeli."""
        data = {
            "stok": [{"cinsi": "IPE200", "stok_boyu": 6000, "adet": 10}],
            "parcalar": [
                {"cinsi": "IPE200", "poz": "A1", "uzunluk": 2500, "adet": 8},
                {"cinsi": "IPE200", "poz": "B1", "uzunluk": 3000, "adet": 5}  # Farklı poz
            ],
            "ayarlar": {"fire_payi": 3},
            "proje": {"proje_ismi": "Test"}
        }

        errors = validate_proje_data(data)
        assert len(errors) == 0

    def test_invalid_stok_in_proje(self):
        """Geçersiz stok kaydı hata vermeli."""
        data = {
            "stok": [{"cinsi": "IPE200", "stok_boyu": 50, "adet": 10}],  # Çok küçük
            "parcalar": [],
            "ayarlar": {},
            "proje": {}
        }

        errors = validate_proje_data(data)
        assert len(errors) > 0


class TestCheckStockPartCompatibility:
    """check_stock_part_compatibility() fonksiyonu testleri."""

    def test_compatible_stock_and_parts(self):
        """Uyumlu stok-parça için tamam=True dönmeli."""
        stok = [StokItem(cinsi="IPE200", stok_boyu=6000, adet=10, kalite="S235JR")]
        parcalar = [ParcaItem(cinsi="IPE200", poz="A1", uzunluk=2500, adet=8, kalite="S235JR")]

        result = check_stock_part_compatibility(parcalar, stok)

        assert result["tamam"] is True
        assert len(result["eksik_profil"]) == 0
        assert len(result["eksik_kalite"]) == 0

    def test_missing_profil(self):
        """Eksik profil tespit edilmeli."""
        stok = [StokItem(cinsi="IPE200", stok_boyu=6000, adet=10)]
        parcalar = [ParcaItem(cinsi="HEA300", poz="A1", uzunluk=2500, adet=8)]

        result = check_stock_part_compatibility(parcalar, stok)

        assert result["tamam"] is False
        assert len(result["eksik_profil"]) > 0

    def test_missing_kalite(self):
        """Eksik kalite tespit edilmeli."""
        stok = [StokItem(cinsi="IPE200", stok_boyu=6000, adet=10, kalite="S235JR")]
        parcalar = [ParcaItem(cinsi="IPE200", poz="A1", uzunluk=2500, adet=8, kalite="S355JR")]

        result = check_stock_part_compatibility(parcalar, stok)

        assert result["tamam"] is False
        assert len(result["eksik_kalite"]) > 0
