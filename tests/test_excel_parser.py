"""
tests/test_excel_parser.py
===========================
parse_xlsx akıllı sütun tanıma ve kalite normalizasyon testleri.

Test edilen bileşenler:
  - backend.excel_io._normalize_kalite  — kalite değeri normalize
  - backend.excel_io._safe_float        — Türkçe virgüllü sayı dönüşümü
  - backend.excel_io._col_score         — keyword eşleşme skoru
  - backend.excel_io.parse_xlsx         — uçtan uca Excel okuma
"""
import pytest
import os
import tempfile

from backend.excel_io import _normalize_kalite, _safe_float, _col_score


# ─────────────────────────────────────────────
#  _normalize_kalite
# ─────────────────────────────────────────────
class TestNormalizeKalite:
    def test_bos_deger_fallback(self):
        assert _normalize_kalite("") == "S235JR"
        assert _normalize_kalite("   ") == "S235JR"
        assert _normalize_kalite(None) == "S235JR"

    def test_kucuk_harf_duzeltme(self):
        assert _normalize_kalite("s235jr") == "S235JR"
        assert _normalize_kalite("s355jr") == "S355JR"
        assert _normalize_kalite("s275j0") == "S275J0"

    def test_kisaltma_tamamlama(self):
        assert _normalize_kalite("S235") == "S235JR"
        assert _normalize_kalite("S355") == "S355JR"
        assert _normalize_kalite("S275") == "S275JR"
        assert _normalize_kalite("S420") == "S420ML"
        assert _normalize_kalite("S460") == "S460ML"

    def test_eski_alman_standardi(self):
        assert _normalize_kalite("ST37") == "St37"
        assert _normalize_kalite("st37") == "St37"
        assert _normalize_kalite("ST52") == "St52"
        assert _normalize_kalite("37")   == "St37"
        assert _normalize_kalite("52")   == "St52"

    def test_bosluklu_yazi(self):
        assert _normalize_kalite("S 235 JR") == "S235JR"
        assert _normalize_kalite("S 355") == "S355JR"

    def test_tire_alt_cizgi_temizleme(self):
        assert _normalize_kalite("S355-JR") == "S355JR"
        assert _normalize_kalite("S355_JR") == "S355JR"

    def test_tam_gecerli_degerler_korunur(self):
        assert _normalize_kalite("S235JR")  == "S235JR"
        assert _normalize_kalite("S355K2")  == "S355K2"
        assert _normalize_kalite("S355J2")  == "S355J2"
        assert _normalize_kalite("S420ML")  == "S420ML"

    def test_bilinmeyen_deger_oldugu_gibi_kalir(self):
        assert _normalize_kalite("X999ZZ") == "X999ZZ"


# ─────────────────────────────────────────────
#  _safe_float
# ─────────────────────────────────────────────
class TestSafeFloat:
    def test_normal_sayi(self):
        assert _safe_float(3000) == 3000.0
        assert _safe_float("3000") == 3000.0

    def test_turkce_virgul(self):
        assert _safe_float("3,5") == 3.5
        assert _safe_float("3000,0") == 3000.0

    def test_float_input(self):
        assert _safe_float(3.0) == 3.0

    def test_none_raises(self):
        with pytest.raises((ValueError, TypeError)):
            _safe_float(None)

    def test_gecersiz_string_raises(self):
        with pytest.raises (ValueError):
            _safe_float("abc")


# ─────────────────────────────────────────────
#  _col_score
# ─────────────────────────────────────────────
class TestColScore:
    # _col_score val_lower'ı _header_normalize ile normalize edilmiş bekler.
    # Keyword'lar da _col_score içinde normalize edilir.

    def test_eslesme_yok(self):
        from backend.excel_io import _header_normalize
        matched, score = _col_score(_header_normalize("notlar"), ["kalite", "grade"])
        assert not matched
        assert score == 0

    def test_kismi_eslesme(self):
        from backend.excel_io import _header_normalize
        val = _header_normalize("kalite sınıfı")   # → "kalite sinifi"
        matched, score = _col_score(val, ["kalite", "çelik kalitesi"])
        assert matched
        assert score == len("kalite")

    def test_daha_uzun_keyword_daha_yuksek_skor(self):
        from backend.excel_io import _header_normalize
        val = _header_normalize("çelik kalitesi")  # → "celik kalitesi"
        _, score_kisa = _col_score(val, ["kalite"])
        _, score_uzun = _col_score(val, ["kalite", "çelik kalitesi"])
        assert score_uzun > score_kisa

    def test_tam_eslesme(self):
        from backend.excel_io import _header_normalize
        matched, score = _col_score(_header_normalize("grade"), ["grade"])
        assert matched
        assert score == len("grade")


# ─────────────────────────────────────────────
#  parse_xlsx — openpyxl ile gerçek dosya testleri
# ─────────────────────────────────────────────
def _openpyxl_available():
    try:
        import openpyxl
        return True
    except ImportError:
        return False


@pytest.mark.skipif(not _openpyxl_available(), reason="openpyxl kurulu değil")
class TestParseXlsx:
    def _create_xlsx(self, headers: list, rows: list, path: str):
        """Geçici .xlsx dosyası oluşturur."""
        from openpyxl import Workbook
        wb = Workbook()
        ws = wb.active
        ws.append(headers)
        for r in rows:
            ws.append(r)
        wb.save(path)

    def test_standart_turkce_baslik(self, tmp_path):
        from backend.excel_io import parse_xlsx
        f = str(tmp_path / "test.xlsx")
        self._create_xlsx(
            ["Poz", "Cinsi", "Uzunluk", "Adet", "Kalite"],
            [["P1", "IPE200", 3000, 2, "S355JR"]],
            f
        )
        sonuc = parse_xlsx(f)
        assert len(sonuc) == 1
        assert sonuc[0]["cinsi"] == "IPE200"
        assert sonuc[0]["uzunluk"] == 3000
        assert sonuc[0]["adet"] == 2
        assert sonuc[0]["kalite"] == "S355JR"

    def test_ingilizce_baslik(self, tmp_path):
        from backend.excel_io import parse_xlsx
        f = str(tmp_path / "test_en.xlsx")
        self._create_xlsx(
            ["Item", "Section", "Length (mm)", "Quantity", "Grade"],
            [["A1", "HEA200", 4500, 3, "S235JR"]],
            f
        )
        sonuc = parse_xlsx(f)
        assert len(sonuc) == 1
        assert sonuc[0]["uzunluk"] == 4500
        assert sonuc[0]["adet"] == 3
        assert sonuc[0]["kalite"] == "S235JR"

    def test_kalite_kisaltma_normalize(self, tmp_path):
        from backend.excel_io import parse_xlsx
        f = str(tmp_path / "test_kisaltma.xlsx")
        self._create_xlsx(
            ["Poz", "Cinsi", "Uzunluk", "Adet", "Kalite"],
            [
                ["P1", "IPE200", 3000, 1, "S355"],    # JR eksik → S355JR olmalı
                ["P2", "IPE200", 2000, 1, "s235jr"],  # küçük harf → S235JR
                ["P3", "IPE200", 1500, 1, "ST37"],    # eski standart → St37
            ],
            f
        )
        sonuc = parse_xlsx(f)
        assert len(sonuc) == 3
        assert sonuc[0]["kalite"] == "S355JR"
        assert sonuc[1]["kalite"] == "S235JR"
        assert sonuc[2]["kalite"] == "St37"

    def test_kalite_sutunu_yoksa_varsayilan(self, tmp_path):
        from backend.excel_io import parse_xlsx
        f = str(tmp_path / "test_nokali.xlsx")
        self._create_xlsx(
            ["Poz", "Cinsi", "Uzunluk", "Adet"],
            [["P1", "IPE200", 3000, 2]],
            f
        )
        sonuc = parse_xlsx(f)
        assert len(sonuc) == 1
        assert sonuc[0]["kalite"] == "S235JR"

    def test_baslik_oncesi_bos_satirlar(self, tmp_path):
        """Header satırının önünde başlık/logo satırları varsa doğru tespit edilmeli."""
        from openpyxl import Workbook
        from backend.excel_io import parse_xlsx
        f = str(tmp_path / "test_oncebos.xlsx")
        wb = Workbook()
        ws = wb.active
        ws.append(["CutOpt Pro Parça Listesi"])  # satır 1 — başlık
        ws.append([])                             # satır 2 — boş
        ws.append(["Poz", "Cinsi", "Uzunluk", "Adet", "Kalite"])  # satır 3 — gerçek header
        ws.append(["P1", "IPE200", 5000, 4, "S275JR"])
        wb.save(f)
        sonuc = parse_xlsx(f)
        assert len(sonuc) == 1
        assert sonuc[0]["uzunluk"] == 5000
        assert sonuc[0]["kalite"] == "S275JR"

    def test_plaka_satirlari_atlanir(self, tmp_path):
        from backend.excel_io import parse_xlsx
        f = str(tmp_path / "test_plaka.xlsx")
        self._create_xlsx(
            ["Poz", "Cinsi", "Uzunluk", "Adet", "Kalite"],
            [
                ["P1", "IPE200", 3000, 1, "S235JR"],
                ["P2", "PL10x200", 2000, 1, "S235JR"],   # plaka → atla
                ["P3", "HEA100", 4000, 2, "S355JR"],
            ],
            f
        )
        sonuc = parse_xlsx(f)
        assert len(sonuc) == 2
        assert all(r["cinsi"] != "PL10x200" for r in sonuc)

    def test_turkce_virgul_uzunluk(self, tmp_path):
        """Excel hücresi Türkçe ondalık virgülü içeriyorsa uzunluk doğru okunmalı."""
        from openpyxl import Workbook
        from backend.excel_io import parse_xlsx
        f = str(tmp_path / "test_virgul.xlsx")
        wb = Workbook()
        ws = wb.active
        ws.append(["Poz", "Cinsi", "Uzunluk", "Adet", "Kalite"])
        ws.append(["P1", "IPE200", "3000,0", "2,0", "S235JR"])
        wb.save(f)
        sonuc = parse_xlsx(f)
        assert len(sonuc) == 1
        assert sonuc[0]["uzunluk"] == 3000
        assert sonuc[0]["adet"] == 2

    def test_gecersiz_uzunluk_atlanir(self, tmp_path):
        from backend.excel_io import parse_xlsx
        f = str(tmp_path / "test_sinir.xlsx")
        self._create_xlsx(
            ["Poz", "Cinsi", "Uzunluk", "Adet", "Kalite"],
            [
                ["P1", "IPE200", 0, 1, "S235JR"],        # 0 → atla
                ["P2", "IPE200", 150000, 1, "S235JR"],   # >100000 → atla
                ["P3", "IPE200", 3000, 1, "S235JR"],     # geçerli
            ],
            f
        )
        sonuc = parse_xlsx(f)
        assert len(sonuc) == 1
        assert sonuc[0]["poz"] == "P3"

    def test_steel_grade_baslik(self, tmp_path):
        """'Steel Grade' başlıklı sütun kalite olarak tanınmalı."""
        from backend.excel_io import parse_xlsx
        f = str(tmp_path / "test_steelgrade.xlsx")
        self._create_xlsx(
            ["Item No", "Profile", "Length (mm)", "Pcs", "Steel Grade"],
            [["A1", "IPE200", 3000, 2, "S355JR"]],
            f
        )
        sonuc = parse_xlsx(f)
        assert len(sonuc) == 1
        assert sonuc[0]["kalite"] == "S355JR"

    def test_celik_kalitesi_baslik(self, tmp_path):
        """'Çelik Kalitesi' başlıklı sütun kalite olarak tanınmalı."""
        from backend.excel_io import parse_xlsx
        f = str(tmp_path / "test_celikkalitesi.xlsx")
        self._create_xlsx(
            ["Poz", "Profil", "Boy", "Adet", "Çelik Kalitesi"],
            [["1", "HEA200", 6000, 3, "S355JR"]],
            f
        )
        sonuc = parse_xlsx(f)
        assert len(sonuc) == 1
        assert sonuc[0]["kalite"] == "S355JR"
