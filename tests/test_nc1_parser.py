"""
tests/test_nc1_parser.py — NC1 Parser birim testleri
"""
import shutil
import pytest
from pathlib import Path

from backend.nc1_parser import parse_nc1, parse_nc1_files, parse_nc1_folder

# E-378.nc1 proje kökünde bulunuyor
NC1_ORNEK = str(Path(__file__).parent.parent / "E-378.nc1")


class TestParseNc1:
    def test_dosya_bulunamadi(self):
        with pytest.raises(FileNotFoundError):
            parse_nc1("olmayan_dosya.nc1")

    def test_temel_alanlar(self):
        veri = parse_nc1(NC1_ORNEK)
        assert veri["poz"]     == "378"
        assert veri["cinsi"]   == "IPE120"
        assert veri["uzunluk"] == 760
        assert veri["adet"]    == 2
        assert veri["kalite"]  == "S275JR"

    def test_delik_sayisi(self):
        veri = parse_nc1(NC1_ORNEK)
        assert len(veri["delikler"]) == 4

    def test_delik_birinci(self):
        veri = parse_nc1(NC1_ORNEK)
        d = veri["delikler"][0]
        assert d["yuzey"] == "v"
        assert d["x"]     == pytest.approx(25.0, abs=0.01)
        assert d["y"]     == pytest.approx(60.0, abs=0.01)
        assert d["cap"]   == pytest.approx(14.0, abs=0.01)

    def test_delik_son(self):
        veri = parse_nc1(NC1_ORNEK)
        d = veri["delikler"][-1]
        assert d["yuzey"] == "v"
        assert d["x"]     == pytest.approx(735.01, abs=0.01)
        assert d["y"]     == pytest.approx(60.0, abs=0.01)

    def test_profil_detay(self):
        veri = parse_nc1(NC1_ORNEK)
        pd = veri["profil_detay"]
        assert pd["tip"]           == "I"
        assert pd["yukseklik"]     == pytest.approx(120.0, abs=0.1)
        assert pd["flans_genislik"] == pytest.approx(64.0, abs=0.1)
        assert pd["web_kalinlik"]  == pytest.approx(4.4,  abs=0.1)

    def test_aciklama_delikli(self):
        """Delikli dosya için aciklama 'Delikli' olmalı."""
        veri = parse_nc1(NC1_ORNEK)
        assert veri["aciklama"] == "Delikli"

    def test_aciklama_deliksiz(self, tmp_path):
        """Deliksiz dosya için aciklama boş olmalı."""
        # Deliksiz minimal NC1 oluştur
        icerik = (
            "ST\r\n** test.nc1\r\n  DPC84N\r\n  999\r\n  001\r\n  999\r\n"
            "  S275JR\r\n  1\r\n  IPE120\r\n  I\r\n"
            "  760.00\r\n  120.00\r\n  64.00\r\n  6.30\r\n  4.40\r\n  7.00\r\n"
            "  10.400\r\n  0.475\r\n  0.000\r\n  0.000\r\n  0.000\r\n  0.000\r\n"
            "\r\n\r\n\r\n\r\nEN\r\n"
        )
        dosya = tmp_path / "test.nc1"
        dosya.write_text(icerik, encoding="utf-8")
        veri = parse_nc1(str(dosya))
        assert veri["aciklama"] == ""

    def test_ref_nokta_alani_var(self):
        """Delik dict'inde ref_nokta alanı bulunmalı."""
        veri = parse_nc1(NC1_ORNEK)
        d = veri["delikler"][0]
        assert "ref_nokta" in d
        assert d["ref_nokta"] == "o"  # E-378.nc1'de separator 'o'

    def test_gecersiz_nc1_dosyasi(self, tmp_path):
        """ST satırı olmayan dosya ValueError üretmeli."""
        dosya = tmp_path / "bozuk.nc1"
        dosya.write_text("XX\ngeçersiz içerik\n", encoding="utf-8")
        with pytest.raises(ValueError, match="ST"):
            parse_nc1(str(dosya))


class TestParseNc1Files:
    def test_tek_dosya(self):
        parcalar, hatalar = parse_nc1_files([NC1_ORNEK])
        assert len(parcalar) == 1
        assert len(hatalar)  == 0

    def test_olmayan_dosya_hata_listesine_gider(self):
        parcalar, hatalar = parse_nc1_files([NC1_ORNEK, "olmayan.nc1"])
        assert len(parcalar) == 1
        assert len(hatalar)  == 1
        assert "olmayan.nc1" in hatalar[0]

    def test_bos_liste(self):
        parcalar, hatalar = parse_nc1_files([])
        assert parcalar == []
        assert hatalar  == []


class TestParseNc1Folder:
    def test_klasor_bulunamadi(self):
        parcalar, hatalar = parse_nc1_folder("olmayan_klasor_xyz")
        assert parcalar == []
        assert len(hatalar) == 1

    def test_klasorde_nc1_var(self, tmp_path):
        shutil.copy(NC1_ORNEK, tmp_path / "test.nc1")
        parcalar, hatalar = parse_nc1_folder(str(tmp_path))
        assert len(parcalar) == 1
        assert parcalar[0]["cinsi"] == "IPE120"
        assert hatalar == []

    def test_bos_klasor(self, tmp_path):
        parcalar, hatalar = parse_nc1_folder(str(tmp_path))
        assert parcalar == []
        assert hatalar  == []

    def test_coklu_nc1(self, tmp_path):
        shutil.copy(NC1_ORNEK, tmp_path / "a.nc1")
        shutil.copy(NC1_ORNEK, tmp_path / "b.nc1")
        parcalar, hatalar = parse_nc1_folder(str(tmp_path))
        assert len(parcalar) == 2
        assert hatalar == []
