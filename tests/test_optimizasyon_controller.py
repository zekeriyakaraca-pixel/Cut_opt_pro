import pytest
from unittest.mock import patch, MagicMock
from controllers.optimizasyon_controller import OptimizasyonController

def test_hafiza_baslangic(mock_app_data):
    controller = OptimizasyonController(mock_app_data)
    assert controller.hafiza_bos_mu() == True
    assert len(controller.hafiza_profilleri()) == 0

def test_stok_ozeti(mock_app_data):
    controller = OptimizasyonController(mock_app_data)
    
    # IPE200 stokta 6000 boyunda 10 adet var
    ozet = controller.stok_ozeti("IPE200", strateji="buyuk_once")
    assert len(ozet) == 1
    assert ozet[0] == (6000, 10)  # (stok_boyu, adet)
    
    # HEA100 stokta 12000 boyunda 5 adet var
    ozet_hea = controller.stok_ozeti("HEA100", strateji="buyuk_once")
    assert len(ozet_hea) == 1
    assert ozet_hea[0] == (12000, 5)

def test_ffd_stok(mock_app_data):
    controller = OptimizasyonController(mock_app_data)
    # FFD için sıralı vermeliyiz (azalan)
    parcalar = [(3000, "P3"), (2000, "P1"), (2000, "P2")]
    
    sonuc, kalan = controller.ffd_stok(parcalar, stok_boy=6000, stok_adet=1, fire_payi=0)
    
    assert len(sonuc) == 1
    assert len(kalan) == 1
    assert kalan[0][0] == 2000
    
    assert sonuc[0]["fire"] == 1000
    assert len(sonuc[0]["kesimler"]) == 2

@patch("controllers.optimizasyon_controller.pdf_kesim_karti_olustur")
def test_pdf_kesim_karti_kaydet(mock_pdf, mock_app_data, tmp_path):
    mock_pdf.return_value = True
    controller = OptimizasyonController(mock_app_data)
    controller._son_sonuclar = {"IPE200": []}  # Mock optimize result
    
    basari, dosya = controller.pdf_kesim_karti_kaydet(str(tmp_path))
    assert basari == True
    assert dosya.endswith(".pdf")
    
@patch("controllers.optimizasyon_controller.pdf_malzeme_listesi_olustur")
def test_pdf_malzeme_listesi_kaydet(mock_pdf, mock_app_data, tmp_path):
    mock_pdf.return_value = True
    controller = OptimizasyonController(mock_app_data)
    controller._son_sonuclar = {"IPE200": []}
    
    basari, dosya = controller.pdf_malzeme_listesi_kaydet(str(tmp_path))
    assert basari == True

@patch("controllers.optimizasyon_controller.pdf_gorsel_kesim_plani")
def test_pdf_gorsel_plan_kaydet(mock_pdf, mock_app_data, tmp_path):
    mock_pdf.return_value = True
    controller = OptimizasyonController(mock_app_data)
    controller._son_sonuclar = {"IPE200": []}
    
    basari, dosyalar = controller.pdf_gorsel_plan_kaydet(str(tmp_path))
    assert basari == True
    assert len(dosyalar) == 1

def test_hafizayi_temizle(mock_app_data):
    controller = OptimizasyonController(mock_app_data)
    controller._hafiza = {"test": "veri"}
    controller._son_sonuclar = {"test": "veri"}
    controller.hafizayi_temizle()
    assert controller.hafiza_bos_mu() == True

@patch("controllers.optimizasyon_controller.optimize_kesim")
def test_optimize(mock_optimize_kesim, mock_app_data):
    # Standart kesim algoritmasını mocklayalım
    mock_optimize_kesim.return_value = [
        {"cubuk_no": 1, "kesimler": [(2500, "P1")], "fire": 3500, "stok_boyu": 6000}
    ]
    
    controller = OptimizasyonController(mock_app_data)
    
    secimler = {
        "IPE200": {
            "S235JR": {
                "stok_list": [(6000, 10)],
                "std_boy": 6000,
                "fiyat_m": 45.0
            }
        }
    }
    
    yeni_sonuclar, hata = controller.optimize(secimler, fire_payi=5, min_fire=0, strateji="buyuk_once")
    
    assert hata is None
    assert "IPE200" in yeni_sonuclar
    assert controller.hafiza_bos_mu() == False
    assert len(controller.hafiza_profilleri()) == 1
    assert controller.hafiza_cubuk_sayisi() > 0

def test_maliyet_hesapla(mock_app_data):
    controller = OptimizasyonController(mock_app_data)
    sonuclar = {
        "IPE200": [
            {"kaynak": "std", "fiyat_m": 45.0, "stok_boyu": 6000, "fire": 1000},
            {"kaynak": "stok", "fiyat_m": 0.0, "stok_boyu": 6000, "fire": 1000}
        ]
    }
    
    # Sadece std kaynaktan maliyet hesaplanıyor (6m * 45 = 270)
    maliyet = controller.maliyet_hesapla(sonuclar)
    assert maliyet == 270.0

@patch("controllers.optimizasyon_controller.kesim_raporu_profil")
def test_txt_kaydet_kesim(mock_rapor, mock_app_data, tmp_path):
    mock_rapor.return_value = "RAPOR ICE_RIGI"
    controller = OptimizasyonController(mock_app_data)
    controller._son_sonuclar = {"IPE200": []}
    
    dosyalar = controller.txt_kaydet("kesim", str(tmp_path))
    assert len(dosyalar) == 1
    assert dosyalar[0].endswith(".txt")

@patch("controllers.optimizasyon_controller.excel_export")
def test_excel_export_opt(mock_export, mock_app_data, tmp_path):
    controller = OptimizasyonController(mock_app_data)
    controller._son_sonuclar = {"IPE200": []}
    
    dosya = controller.excel_export(str(tmp_path))
    assert dosya.endswith(".xlsx")
    mock_export.assert_called_once()

def test_stok_ozeti_eski_once(mock_app_data):
    controller = OptimizasyonController(mock_app_data)
    # tarihe göre sıralama (01.01.2026 vs 02.01.2026)
    ozet = controller.stok_ozeti("HEB100", strateji="eski_once")
    # boş list, test empty condition
    assert len(ozet) == 0

def test_uyumsuzluk(mock_app_data):
    controller = OptimizasyonController(mock_app_data)
    res = controller.uyumsuzluk_kontrol(["IPE200"])
    assert isinstance(res, dict)
    
from controllers.optimizasyon_controller import YedekController
@patch("backend.veri.yedek_al")
@patch("backend.veri.yedekten_yukle")
@patch("backend.veri.sync_stok")
def test_yedek_geri_yukle(mock_sync, mock_yukle, mock_yedek, mock_app_data):
    mock_yukle.return_value = {"stok": []}
    y_ctrl = YedekController(mock_app_data)
    basari, msj = y_ctrl.geri_yukle("test_path")
    assert basari == True
    mock_sync.assert_called_once()

