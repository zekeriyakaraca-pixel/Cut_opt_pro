"""
Rapor Modülü Testleri - backend/reports/
=========================================
Phase 4 import ve temel davranış testleri.

pytest ile çalıştırın:
    pytest tests/test_reports.py -v
"""

import pytest


# ═══════════════════════════════════════════════════════════════════════════
#  IMPORT TESTLERİ
# ═══════════════════════════════════════════════════════════════════════════

class TestReportsImports:
    """Tüm rapor modülleri doğru import edilebilmeli."""

    def test_base_module_imports(self):
        from backend.reports.base import BaseReport, BasePDFReport, BaseExcelReport
        assert BaseReport is not None
        assert BasePDFReport is not None
        assert BaseExcelReport is not None

    def test_base_colors_import(self):
        from backend.reports.base import PDFColors, ExcelColors
        assert PDFColors.HEADER_BG == "#131c2e"
        assert ExcelColors.ACCENT_BLUE == "2d7dd2"

    def test_pdf_module_imports(self):
        from backend.reports.pdf import CuttingCardPDF, MaterialListPDF, VisualPlanPDF
        assert CuttingCardPDF is not None
        assert MaterialListPDF is not None
        assert VisualPlanPDF is not None

    def test_excel_module_imports(self):
        from backend.reports.excel import ExcelExporter, ExcelParser
        assert ExcelExporter is not None
        assert ExcelParser is not None

    def test_txt_module_imports(self):
        from backend.reports.txt import TxtCuttingReport, TxtMaterialReport, TxtOperatorCard
        assert TxtCuttingReport is not None
        assert TxtMaterialReport is not None
        assert TxtOperatorCard is not None

    def test_top_level_imports(self):
        from backend.reports import (
            CuttingCardPDF, MaterialListPDF, VisualPlanPDF,
            ExcelExporter, ExcelParser,
            TxtCuttingReport, TxtMaterialReport, TxtOperatorCard,
            generate_pdf_cutting_card, generate_pdf_material_list,
            generate_pdf_visual_plan, generate_excel_report, parse_excel_parts,
        )
        assert generate_pdf_cutting_card is not None
        assert generate_excel_report is not None

    def test_excel_styles_import(self):
        from backend.reports.excel.styles import Colors, Styles, EfficiencyThresholds
        assert Colors.ACCENT_BLUE == "2d7dd2"
        assert EfficiencyThresholds.HIGH == 95
        assert EfficiencyThresholds.MEDIUM == 85


# ═══════════════════════════════════════════════════════════════════════════
#  STİL MODÜLü TESTLERİ
# ═══════════════════════════════════════════════════════════════════════════

class TestExcelStyles:
    """Excel stil yardımcıları doğru çalışmalı."""

    def test_make_border(self):
        from backend.reports.excel.styles import make_border
        border = make_border()
        assert border is not None
        assert border.left.style == "thin"

    def test_make_fill(self):
        from backend.reports.excel.styles import make_fill
        fill = make_fill("2d7dd2")
        assert fill is not None
        assert fill.patternType == "solid"

    def test_make_font(self):
        from backend.reports.excel.styles import make_font
        font = make_font(bold=True, size=12)
        assert font.bold is True
        assert font.size == 12

    def test_make_align(self):
        from backend.reports.excel.styles import make_align
        align = make_align("center")
        assert align.horizontal == "center"

    def test_styles_header_cell(self):
        from backend.reports.excel.styles import Styles
        style = Styles.header_cell()
        assert "font" in style
        assert "fill" in style
        assert "align" in style
        assert "border" in style

    def test_styles_efficiency_cell_green(self):
        from backend.reports.excel.styles import Styles, Colors
        style = Styles.efficiency_cell(97.0)
        # openpyxl RGB'ye "00" alpha prefix ekler → son 6 karakter karşılaştır
        assert style["fill"].fgColor.rgb.endswith(Colors.GREEN_LIGHT.lower())

    def test_styles_efficiency_cell_orange(self):
        from backend.reports.excel.styles import Styles, Colors
        style = Styles.efficiency_cell(90.0)
        assert style["fill"].fgColor.rgb.endswith(Colors.ORANGE_LIGHT.lower())

    def test_styles_efficiency_cell_red(self):
        from backend.reports.excel.styles import Styles, Colors
        style = Styles.efficiency_cell(80.0)
        assert style["fill"].fgColor.rgb.endswith(Colors.RED_LIGHT.lower())


# ═══════════════════════════════════════════════════════════════════════════
#  SINIF ÖRNEK TESTLERİ
# ═══════════════════════════════════════════════════════════════════════════

class TestPDFClassInstantiation:
    """PDF rapor sınıfları örnek alınabilmeli."""

    def test_cutting_card_instantiation(self):
        from backend.reports.pdf.cutting_card import CuttingCardPDF
        card = CuttingCardPDF()
        assert card is not None
        assert hasattr(card, "generate")

    def test_material_list_instantiation(self):
        from backend.reports.pdf.material_list import MaterialListPDF
        mat = MaterialListPDF()
        assert mat is not None
        assert hasattr(mat, "generate")

    def test_visual_plan_instantiation(self):
        from backend.reports.pdf.visual_plan import VisualPlanPDF
        vp = VisualPlanPDF()
        assert vp is not None
        assert hasattr(vp, "generate")


class TestExcelClassInstantiation:
    """Excel rapor sınıfları örnek alınabilmeli."""

    def test_exporter_instantiation(self):
        from backend.reports.excel.exporter import ExcelExporter
        exp = ExcelExporter()
        assert exp is not None
        assert hasattr(exp, "generate")
        assert hasattr(exp, "export")

    def test_parser_instantiation(self):
        from backend.reports.excel.parser import ExcelParser
        parser = ExcelParser()
        assert parser is not None
        assert hasattr(parser, "parse")


# ═══════════════════════════════════════════════════════════════════════════
#  TXT RAPOR RENDER TESTLERİ
# ═══════════════════════════════════════════════════════════════════════════

# Paylaşılan test verisi
PROJE = {"proje_ismi": "Test Projesi", "firma_ismi": "Test Firma"}
STOK_BOYLARI = {"IPE200": 6000, "IPE160": 6000}
SONUCLAR = {
    "IPE200": [
        {
            "stok_boyu": 6000,
            "kesimler": [(2500, "A1"), (1800, "A2"), (1550, "A3")],
            "kullanilan": 5850,
            "fire": 150,
            "verimlilik": 97.5,
        },
        {
            "stok_boyu": 6000,
            "kesimler": [(2500, "A1"), (2500, "A1")],
            "kullanilan": 5000,
            "fire": 1000,
            "verimlilik": 83.3,
        },
    ],
    "IPE160": [
        {
            "stok_boyu": 6000,
            "kesimler": [(3000, "B1"), (2800, "B2")],
            "kullanilan": 5800,
            "fire": 200,
            "verimlilik": 96.7,
        },
    ],
}
STOK_DATA = [
    {"cinsi": "IPE200", "adet": 5, "stok_boyu": 6000},
    {"cinsi": "IPE160", "adet": 0, "stok_boyu": 6000},
]


class TestTxtCuttingReport:
    """TxtCuttingReport doğru çıktı üretmeli."""

    def test_render_returns_string(self):
        from backend.reports.txt import TxtCuttingReport
        rpr = TxtCuttingReport()
        metin = rpr.render(SONUCLAR, STOK_BOYLARI, 3, PROJE)
        assert isinstance(metin, str)
        assert len(metin) > 0

    def test_render_contains_profil(self):
        from backend.reports.txt import TxtCuttingReport
        rpr = TxtCuttingReport()
        metin = rpr.render(SONUCLAR, STOK_BOYLARI, 3, PROJE)
        assert "IPE200" in metin
        assert "IPE160" in metin

    def test_render_contains_proje_ismi(self):
        from backend.reports.txt import TxtCuttingReport
        rpr = TxtCuttingReport()
        metin = rpr.render(SONUCLAR, STOK_BOYLARI, 3, PROJE)
        assert "Test Projesi" in metin

    def test_render_contains_kesimler(self):
        from backend.reports.txt import TxtCuttingReport
        rpr = TxtCuttingReport()
        metin = rpr.render(SONUCLAR, STOK_BOYLARI, 3, PROJE)
        assert "2500mm" in metin
        assert "A1" in metin

    def test_generate_without_file(self):
        from backend.reports.txt import TxtCuttingReport
        rpr = TxtCuttingReport()
        result = rpr.generate(SONUCLAR, STOK_BOYLARI, 3, PROJE)
        assert result is True

    def test_save_and_read(self, tmp_path):
        from backend.reports.txt import TxtCuttingReport
        rpr = TxtCuttingReport()
        dosya = str(tmp_path / "kesim.txt")
        metin = rpr.render(SONUCLAR, STOK_BOYLARI, 3, PROJE)
        rpr.save(dosya, metin)
        with open(dosya, encoding="utf-8") as f:
            okunan = f.read()
        assert okunan == metin


class TestTxtMaterialReport:
    """TxtMaterialReport doğru çıktı üretmeli."""

    def test_render_returns_string(self):
        from backend.reports.txt import TxtMaterialReport
        rpr = TxtMaterialReport()
        metin = rpr.render(SONUCLAR, STOK_BOYLARI, STOK_DATA, PROJE)
        assert isinstance(metin, str)
        assert len(metin) > 0

    def test_render_contains_profil(self):
        from backend.reports.txt import TxtMaterialReport
        rpr = TxtMaterialReport()
        metin = rpr.render(SONUCLAR, STOK_BOYLARI, STOK_DATA, PROJE)
        assert "IPE200" in metin
        assert "IPE160" in metin

    def test_render_contains_toplam(self):
        from backend.reports.txt import TxtMaterialReport
        rpr = TxtMaterialReport()
        metin = rpr.render(SONUCLAR, STOK_BOYLARI, STOK_DATA, PROJE)
        assert "TOPLAM" in metin

    def test_render_siparis_gosterilir(self):
        from backend.reports.txt import TxtMaterialReport
        rpr = TxtMaterialReport()
        metin = rpr.render(SONUCLAR, STOK_BOYLARI, STOK_DATA, PROJE)
        # IPE160 stokta yok, sipariş gösterilmeli
        assert "SİPARİŞ" in metin

    def test_generate_without_file(self):
        from backend.reports.txt import TxtMaterialReport
        rpr = TxtMaterialReport()
        result = rpr.generate(SONUCLAR, STOK_BOYLARI, STOK_DATA, PROJE)
        assert result is True

    def test_save_and_read(self, tmp_path):
        from backend.reports.txt import TxtMaterialReport
        rpr = TxtMaterialReport()
        dosya = str(tmp_path / "malzeme.txt")
        metin = rpr.render(SONUCLAR, STOK_BOYLARI, STOK_DATA, PROJE)
        rpr.save(dosya, metin)
        with open(dosya, encoding="utf-8") as f:
            okunan = f.read()
        assert okunan == metin


class TestTxtOperatorCard:
    """TxtOperatorCard doğru çıktı üretmeli."""

    def test_render_returns_string(self):
        from backend.reports.txt import TxtOperatorCard
        card = TxtOperatorCard()
        metin = card.render("IPE200", SONUCLAR["IPE200"], 6000, PROJE)
        assert isinstance(metin, str)
        assert len(metin) > 0

    def test_render_contains_profil(self):
        from backend.reports.txt import TxtOperatorCard
        card = TxtOperatorCard()
        metin = card.render("IPE200", SONUCLAR["IPE200"], 6000, PROJE)
        assert "IPE200" in metin

    def test_render_contains_op_no(self):
        from backend.reports.txt import TxtOperatorCard
        card = TxtOperatorCard()
        metin = card.render("IPE200", SONUCLAR["IPE200"], 6000, PROJE)
        assert "Op.#1" in metin

    def test_render_contains_kesimler(self):
        from backend.reports.txt import TxtOperatorCard
        card = TxtOperatorCard()
        metin = card.render("IPE200", SONUCLAR["IPE200"], 6000, PROJE)
        assert "2500mm" in metin

    def test_gruplama_dogru(self):
        from backend.reports.txt import TxtOperatorCard
        card = TxtOperatorCard()
        gruplar = card._grupla(SONUCLAR["IPE200"])
        assert len(gruplar) == 2  # 2 farklı kesim düzeni

    def test_generate_without_file(self):
        from backend.reports.txt import TxtOperatorCard
        card = TxtOperatorCard()
        result = card.generate("IPE200", SONUCLAR["IPE200"], 6000, PROJE)
        assert result is True

    def test_save_and_read(self, tmp_path):
        from backend.reports.txt import TxtOperatorCard
        card = TxtOperatorCard()
        dosya = str(tmp_path / "operator.txt")
        metin = card.render("IPE200", SONUCLAR["IPE200"], 6000, PROJE)
        card.save(dosya, metin)
        with open(dosya, encoding="utf-8") as f:
            okunan = f.read()
        assert okunan == metin


# ═══════════════════════════════════════════════════════════════════════════
#  GERİYE UYUMLULUK TESTLERİ
# ═══════════════════════════════════════════════════════════════════════════

class TestBackwardCompatibility:
    """Eski API'lar hala çalışmalı."""

    def test_old_pdf_export_importable(self):
        from backend.pdf_export import (
            pdf_kesim_karti_olustur,
            pdf_malzeme_listesi_olustur,
            pdf_gorsel_kesim_plani,
        )
        assert pdf_kesim_karti_olustur is not None
        assert pdf_malzeme_listesi_olustur is not None
        assert pdf_gorsel_kesim_plani is not None

    def test_old_excel_io_importable(self):
        from backend.excel_io import parse_xlsx, excel_export
        assert parse_xlsx is not None
        assert excel_export is not None
