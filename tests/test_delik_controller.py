"""
tests/test_delik_controller.py — DelikController birim testleri
"""
import pytest
from controllers.delik_controller import DelikController


def _app_data(parcalar=None, ayarlar=None):
    return {
        "parcalar": parcalar or [],
        "stok": [],
        "ayarlar": ayarlar or {"fire_payi": 3},
        "proje": {"proje_ismi": "Test Proje"},
    }


def _sonuclar(cinsi="IPE120", kesimler=None):
    return {
        cinsi: [
            {
                "cubuk_no": 1,
                "stok_boyu": 6000,
                "verimlilik": 98.5,
                "kesimler": kesimler or [(760, "378")],
                "fire": 5240,
                "kalite": "S275JR",
            }
        ]
    }


class TestProfilListesi:
    def test_deliksiz_parca_listelenmez(self):
        veri = _app_data(parcalar=[
            {"poz": "A1", "cinsi": "IPE120", "uzunluk": 500, "adet": 1,
             "kalite": "S235JR", "aciklama": "", "delikler": []},
        ])
        ctrl = DelikController(veri, _sonuclar())
        assert "IPE120" not in ctrl.profil_listesi()

    def test_delikli_parca_listelenir(self):
        veri = _app_data(parcalar=[
            {"poz": "378", "cinsi": "IPE120", "uzunluk": 760, "adet": 2,
             "kalite": "S275JR", "aciklama": "", "delikler": [
                 {"yuzey": "v", "x": 25.0, "y": 60.0, "cap": 14.0}
             ]},
        ])
        ctrl = DelikController(veri, _sonuclar())
        assert "IPE120" in ctrl.profil_listesi()

    def test_bos_parca_listesi(self):
        ctrl = DelikController(_app_data(), _sonuclar())
        assert ctrl.profil_listesi() == []


class TestCubukDelikListesi:
    @pytest.fixture
    def ctrl(self):
        veri = _app_data(parcalar=[
            {"poz": "378", "cinsi": "IPE120", "uzunluk": 760, "adet": 2,
             "kalite": "S275JR", "aciklama": "", "delikler": [
                 {"yuzey": "v", "x": 25.0,  "y": 60.0, "cap": 14.0},
                 {"yuzey": "v", "x": 735.0, "y": 60.0, "cap": 14.0},
             ]},
        ])
        return DelikController(veri, _sonuclar())

    def test_cubuk_sayisi(self, ctrl):
        cubuklar = ctrl.cubuk_delik_listesi("IPE120")
        assert len(cubuklar) == 1

    def test_cubuk_no(self, ctrl):
        cubuklar = ctrl.cubuk_delik_listesi("IPE120")
        assert cubuklar[0]["cubuk_no"] == 1

    def test_delik_sayisi_cubukta(self, ctrl):
        cubuklar = ctrl.cubuk_delik_listesi("IPE120")
        delikler = cubuklar[0]["kesimler"][0]["delikler"]
        assert len(delikler) == 2

    def test_x_abs_hesabi(self, ctrl):
        """offset=0 olunca x_abs == x."""
        cubuklar = ctrl.cubuk_delik_listesi("IPE120")
        d = cubuklar[0]["kesimler"][0]["delikler"][0]
        assert d["x_abs"] == pytest.approx(25.0, abs=0.01)

    def test_x_abs_ikinci_kesim_ofseti(self):
        """İkinci kesimin x_abs değeri offset + x olmalı."""
        veri = _app_data(parcalar=[
            {"poz": "A1", "cinsi": "IPE120", "uzunluk": 500, "adet": 1,
             "kalite": "S235JR", "aciklama": "", "delikler": []},
            {"poz": "A2", "cinsi": "IPE120", "uzunluk": 400, "adet": 1,
             "kalite": "S235JR", "aciklama": "", "delikler": [
                 {"yuzey": "v", "x": 50.0, "y": 30.0, "cap": 12.0}
             ]},
        ])
        son = {
            "IPE120": [{
                "cubuk_no": 1, "stok_boyu": 6000, "verimlilik": 99.0,
                "kesimler": [(500, "A1"), (400, "A2")],
                "fire": 0, "kalite": "S235JR",
            }]
        }
        ctrl = DelikController(veri, son)
        cubuklar = ctrl.cubuk_delik_listesi("IPE120")
        # A2'nin ofseti = 500 + fire_payi(3) = 503
        d = cubuklar[0]["kesimler"][1]["delikler"][0]
        assert d["x_abs"] == pytest.approx(503 + 50.0, abs=0.01)

    def test_bilinmeyen_profil_bos_liste(self, ctrl):
        assert ctrl.cubuk_delik_listesi("HEA200") == []

    def test_deliksiz_kesim_bos_delik(self, ctrl):
        veri = _app_data(parcalar=[
            {"poz": "B1", "cinsi": "HEA200", "uzunluk": 1000, "adet": 1,
             "kalite": "S235JR", "aciklama": "", "delikler": []},
        ])
        son = {"HEA200": [{"cubuk_no": 1, "stok_boyu": 6000, "verimlilik": 90.0,
                           "kesimler": [(1000, "B1")], "fire": 5000, "kalite": "S235JR"}]}
        c = DelikController(veri, son)
        cubuklar = c.cubuk_delik_listesi("HEA200")
        assert cubuklar[0]["kesimler"][0]["delikler"] == []


class TestToplam:
    def test_toplam_delik_sayisi(self):
        veri = _app_data(parcalar=[
            {"poz": "378", "cinsi": "IPE120", "uzunluk": 760, "adet": 2,
             "kalite": "S275JR", "aciklama": "", "delikler": [
                 {"yuzey": "v", "x": 25.0, "y": 60.0, "cap": 14.0},
                 {"yuzey": "v", "x": 80.0, "y": 60.0, "cap": 14.0},
             ]},
        ])
        ctrl = DelikController(veri, _sonuclar())
        assert ctrl.toplam_delik_sayisi("IPE120") == 2
        assert ctrl.toplam_delik_sayisi("HEA200") == 0


class TestTxtRapor:
    def test_txt_kaydedilir(self, tmp_path):
        veri = _app_data(parcalar=[
            {"poz": "378", "cinsi": "IPE120", "uzunluk": 760, "adet": 2,
             "kalite": "S275JR", "aciklama": "", "delikler": [
                 {"yuzey": "v", "x": 25.0, "y": 60.0, "cap": 14.0},
             ]},
        ])
        ctrl = DelikController(veri, _sonuclar())
        dosya = str(tmp_path / "delik.txt")
        ctrl.txt_delik_raporu_kaydet(dosya, "IPE120")

        icerik = open(dosya, encoding="utf-8").read()
        assert "IPE120" in icerik
        assert "378" in icerik
        assert "25.00" in icerik
