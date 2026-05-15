"""
Model Testleri - backend/core/data/models.py

pytest ile çalıştırın:
    pytest tests/test_models.py -v
    pytest tests/test_models.py::TestStokItem -v
"""

import pytest
from backend.core.data.models import (
    StokItem,
    ParcaItem,
    ProjeInfo,
    Ayarlar,
    KesimSonucu,
    ProjeData
)


# ═══════════════════════════════════════════════════════════════════════════
#  StokItem Testleri
# ═══════════════════════════════════════════════════════════════════════════

class TestStokItem:
    """StokItem dataclass testleri."""

    def test_valid_stok_creation(self):
        """Geçerli stok kaydı oluşturulabilmeli."""
        stok = StokItem(
            cinsi="IPE200",
            stok_boyu=6000,
            adet=10,
            kalite="S235JR",
            fiyat_m=45.50
        )

        assert stok.cinsi == "IPE200"
        assert stok.stok_boyu == 6000
        assert stok.adet == 10
        assert stok.kalite == "S235JR"
        assert stok.fiyat_m == 45.50

    def test_default_values(self):
        """Varsayılan değerler doğru atanmalı."""
        stok = StokItem(cinsi="HEA200", stok_boyu=6000, adet=5)

        assert stok.kalite == "S235JR"
        assert stok.notlar == ""
        assert stok.fiyat_m == 0.0
        assert stok.tarih != ""  # Otomatik tarih

    def test_invalid_empty_cinsi(self):
        """Boş profil cinsi ValueError fırlatmalı."""
        with pytest.raises(ValueError, match="Profil cinsi geçerli"):
            StokItem(cinsi="", stok_boyu=6000, adet=10)

    def test_invalid_zero_stok_boyu(self):
        """Sıfır/negatif stok boyu ValueError fırlatmalı."""
        with pytest.raises(ValueError, match="Stok boyu pozitif olmalı"):
            StokItem(cinsi="IPE200", stok_boyu=0, adet=10)

        with pytest.raises(ValueError, match="Stok boyu pozitif olmalı"):
            StokItem(cinsi="IPE200", stok_boyu=-100, adet=10)

    def test_invalid_too_long_stok_boyu(self):
        """Çok büyük stok boyu ValueError fırlatmalı."""
        with pytest.raises(ValueError, match="Stok boyu çok büyük"):
            StokItem(cinsi="IPE200", stok_boyu=30000, adet=10)

    def test_invalid_negative_adet(self):
        """Negatif adet ValueError fırlatmalı."""
        with pytest.raises(ValueError, match="Adet negatif olamaz"):
            StokItem(cinsi="IPE200", stok_boyu=6000, adet=-5)

    def test_invalid_negative_fiyat(self):
        """Negatif fiyat ValueError fırlatmalı."""
        with pytest.raises(ValueError, match="Fiyat negatif olamaz"):
            StokItem(cinsi="IPE200", stok_boyu=6000, adet=10, fiyat_m=-10.5)

    def test_stok_boyu_type_conversion(self):
        """Stok boyu float'tan int'e çevrilmeli."""
        stok = StokItem(cinsi="IPE200", stok_boyu=6000.7, adet=10)
        assert stok.stok_boyu == 6000
        assert isinstance(stok.stok_boyu, int)

    def test_adet_type_conversion(self):
        """Adet float'tan int'e çevrilmeli."""
        stok = StokItem(cinsi="IPE200", stok_boyu=6000, adet=10.9)
        assert stok.adet == 10
        assert isinstance(stok.adet, int)

    def test_to_dict(self):
        """to_dict() metodu çalışmalı."""
        stok = StokItem(cinsi="IPE200", stok_boyu=6000, adet=10)
        d = stok.to_dict()

        assert isinstance(d, dict)
        assert d["cinsi"] == "IPE200"
        assert d["stok_boyu"] == 6000
        assert d["adet"] == 10


# ═══════════════════════════════════════════════════════════════════════════
#  ParcaItem Testleri
# ═══════════════════════════════════════════════════════════════════════════

class TestParcaItem:
    """ParcaItem dataclass testleri."""

    def test_valid_parca_creation(self):
        """Geçerli parça kaydı oluşturulabilmeli."""
        parca = ParcaItem(
            cinsi="IPE200",
            poz="A1",
            uzunluk=2500,
            adet=8,
            kalite="S355JR",
            notlar="Kolon parçası"
        )

        assert parca.cinsi == "IPE200"
        assert parca.poz == "A1"
        assert parca.uzunluk == 2500
        assert parca.adet == 8
        assert parca.kalite == "S355JR"
        assert parca.notlar == "Kolon parçası"

    def test_default_kalite(self):
        """Varsayılan kalite S235JR olmalı."""
        parca = ParcaItem(cinsi="HEA200", poz="B1", uzunluk=3000, adet=5)
        assert parca.kalite == "S235JR"

    def test_invalid_empty_poz(self):
        """Boş poz ValueError fırlatmalı."""
        with pytest.raises(ValueError, match="Poz numarası geçerli"):
            ParcaItem(cinsi="IPE200", poz="", uzunluk=2500, adet=8)

    def test_invalid_zero_uzunluk(self):
        """Sıfır/negatif uzunluk ValueError fırlatmalı."""
        with pytest.raises(ValueError, match="Uzunluk pozitif olmalı"):
            ParcaItem(cinsi="IPE200", poz="A1", uzunluk=0, adet=8)

    def test_invalid_zero_adet(self):
        """Sıfır adet ValueError fırlatmalı."""
        with pytest.raises(ValueError, match="Adet pozitif olmalı"):
            ParcaItem(cinsi="IPE200", poz="A1", uzunluk=2500, adet=0)

    def test_uzunluk_type_conversion(self):
        """Uzunluk float'tan int'e çevrilmeli."""
        parca = ParcaItem(cinsi="IPE200", poz="A1", uzunluk=2500.8, adet=8)
        assert parca.uzunluk == 2500
        assert isinstance(parca.uzunluk, int)

    def test_to_dict(self):
        """to_dict() metodu çalışmalı."""
        parca = ParcaItem(cinsi="IPE200", poz="A1", uzunluk=2500, adet=8)
        d = parca.to_dict()

        assert isinstance(d, dict)
        assert d["poz"] == "A1"
        assert d["uzunluk"] == 2500


# ═══════════════════════════════════════════════════════════════════════════
#  ProjeInfo Testleri
# ═══════════════════════════════════════════════════════════════════════════

class TestProjeInfo:
    """ProjeInfo dataclass testleri."""

    def test_default_proje_info(self):
        """Varsayılan değerler atanmalı."""
        proje = ProjeInfo()

        assert proje.proje_ismi == "Proje 1"
        assert proje.firma_ismi == ""
        assert proje.yuklenici_firma == ""
        assert proje.hazirlayan == ""

    def test_custom_proje_info(self):
        """Özel değerler atanmalı."""
        proje = ProjeInfo(
            proje_ismi="Fabrika İnşaatı",
            firma_ismi="ABC İnşaat",
            hazirlayan="Ahmet Yılmaz"
        )

        assert proje.proje_ismi == "Fabrika İnşaatı"
        assert proje.firma_ismi == "ABC İnşaat"
        assert proje.hazirlayan == "Ahmet Yılmaz"

    def test_is_valid(self):
        """is_valid() metodu doğru çalışmalı."""
        proje1 = ProjeInfo(proje_ismi="Test")
        assert proje1.is_valid() is True

        # Boşluk otomatik temizlenip "Proje 1" olur
        proje2 = ProjeInfo(proje_ismi="  ")
        assert proje2.proje_ismi == "Proje 1"  # __post_init__ varsayılana çevirir


# ═══════════════════════════════════════════════════════════════════════════
#  Ayarlar Testleri
# ═══════════════════════════════════════════════════════════════════════════

class TestAyarlar:
    """Ayarlar dataclass testleri."""

    def test_default_ayarlar(self):
        """Varsayılan ayarlar doğru olmalı."""
        ayar = Ayarlar()

        assert ayar.fire_payi == 3
        assert ayar.min_fire == 0

    def test_custom_ayarlar(self):
        """Özel ayarlar atanmalı."""
        ayar = Ayarlar(fire_payi=5, min_fire=500)

        assert ayar.fire_payi == 5
        assert ayar.min_fire == 500

    def test_invalid_negative_fire_payi(self):
        """Negatif fire payı ValueError fırlatmalı."""
        with pytest.raises(ValueError, match="Fire payı negatif olamaz"):
            Ayarlar(fire_payi=-1)

    def test_invalid_too_large_fire_payi(self):
        """Çok büyük fire payı ValueError fırlatmalı."""
        with pytest.raises(ValueError, match="Fire payı çok büyük"):
            Ayarlar(fire_payi=100)


# ═══════════════════════════════════════════════════════════════════════════
#  KesimSonucu Testleri
# ═══════════════════════════════════════════════════════════════════════════

class TestKesimSonucu:
    """KesimSonucu dataclass testleri."""

    def test_valid_kesim_sonucu(self):
        """Geçerli kesim sonucu oluşturulmalı."""
        sonuc = KesimSonucu(
            cubuk_no=1,
            kesimler=[(2500, "A1"), (2400, "A2")],
            kullanilan=4900,
            fire=100,
            stok_boyu=6000,
            verimlilik=98.3
        )

        assert sonuc.cubuk_no == 1
        assert len(sonuc.kesimler) == 2
        assert sonuc.verimlilik == 98.3

    def test_invalid_zero_cubuk_no(self):
        """Sıfır çubuk no ValueError fırlatmalı."""
        with pytest.raises(ValueError, match="Çubuk no pozitif olmalı"):
            KesimSonucu(
                cubuk_no=0,
                kesimler=[],
                kullanilan=0,
                fire=0,
                stok_boyu=6000,
                verimlilik=0
            )

    def test_invalid_verimlilik_out_of_range(self):
        """100'den büyük verimlilik ValueError fırlatmalı."""
        with pytest.raises(ValueError, match="Verimlilik 0-100 arası olmalı"):
            KesimSonucu(
                cubuk_no=1,
                kesimler=[],
                kullanilan=0,
                fire=0,
                stok_boyu=6000,
                verimlilik=150
            )


# ═══════════════════════════════════════════════════════════════════════════
#  ProjeData Testleri
# ═══════════════════════════════════════════════════════════════════════════

class TestProjeData:
    """ProjeData dataclass testleri."""

    def test_empty_proje_data(self):
        """Boş proje verisi oluşturulabilmeli."""
        proje = ProjeData()

        assert len(proje.stok) == 0
        assert len(proje.parcalar) == 0
        assert isinstance(proje.ayarlar, Ayarlar)
        assert isinstance(proje.proje, ProjeInfo)

    def test_from_dict_valid(self):
        """from_dict() geçerli veriyi parse etmeli."""
        data = {
            "stok": [
                {"cinsi": "IPE200", "stok_boyu": 6000, "adet": 10}
            ],
            "parcalar": [
                {"cinsi": "IPE200", "poz": "A1", "uzunluk": 2500, "adet": 8}
            ],
            "ayarlar": {"fire_payi": 3},
            "proje": {"proje_ismi": "Test Projesi"}
        }

        proje = ProjeData.from_dict(data)

        assert len(proje.stok) == 1
        assert len(proje.parcalar) == 1
        assert proje.stok[0].cinsi == "IPE200"
        assert proje.parcalar[0].poz == "A1"
        assert proje.proje.proje_ismi == "Test Projesi"

    def test_from_dict_empty(self):
        """from_dict() boş dict'i handle etmeli."""
        proje = ProjeData.from_dict({})

        assert len(proje.stok) == 0
        assert len(proje.parcalar) == 0

    def test_to_dict(self):
        """to_dict() JSON serializable dict dönmeli."""
        proje = ProjeData()
        proje.stok.append(StokItem(cinsi="IPE200", stok_boyu=6000, adet=10))

        d = proje.to_dict()

        assert isinstance(d, dict)
        assert "stok" in d
        assert "parcalar" in d
        assert len(d["stok"]) == 1

    def test_round_trip(self):
        """to_dict() → from_dict() round-trip çalışmalı."""
        original = ProjeData()
        original.stok.append(StokItem(cinsi="IPE200", stok_boyu=6000, adet=10))
        original.parcalar.append(ParcaItem(cinsi="IPE200", poz="A1", uzunluk=2500, adet=8))

        # Serialize
        d = original.to_dict()

        # Deserialize
        restored = ProjeData.from_dict(d)

        assert len(restored.stok) == 1
        assert len(restored.parcalar) == 1
        assert restored.stok[0].cinsi == "IPE200"
        assert restored.parcalar[0].poz == "A1"

    def test_stok_summary(self):
        """stok_summary() metodu çalışmalı."""
        proje = ProjeData()
        proje.stok.append(StokItem(cinsi="IPE200", stok_boyu=6000, adet=10))
        proje.parcalar.append(ParcaItem(cinsi="IPE200", poz="A1", uzunluk=2500, adet=8))

        summary = proje.stok_summary()

        assert "1 kayıt" in summary  # stok
        assert "1 kayıt" in summary  # parça
