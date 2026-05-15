import pytest
from unittest.mock import patch
from controllers.stok_controller import StokController

def test_stok_listesi_al_filtreleme(mock_app_data):
    controller = StokController(mock_app_data)
    
    # Tüm liste
    sonuc = controller.stok_listesi_al()
    assert len(sonuc) == 2
    
    # Sadece IPE200
    sonuc = controller.stok_listesi_al(profil_filtre="IPE200")
    assert len(sonuc) == 1
    assert sonuc[0][1]["cinsi"] == "IPE200"
    
    # Arama
    sonuc = controller.stok_listesi_al(arama="Özel")
    assert len(sonuc) == 1
    assert sonuc[0][1]["cinsi"] == "HEA100"

def test_stok_listesi_al_siralama(mock_app_data):
    controller = StokController(mock_app_data)
    
    # Boya göre azalan
    sonuc = controller.stok_listesi_al(siralama="stok_boyu", siralama_yon="desc")
    assert len(sonuc) == 2
    assert sonuc[0][1]["stok_boyu"] == 12000
    assert sonuc[1][1]["stok_boyu"] == 6000
    
    # Adete göre sıralama
    sonuc = controller.stok_listesi_al(siralama="adet", siralama_yon="desc")
    assert sonuc[0][1]["adet"] == 10

@patch("controllers.stok_controller.sync_stok")
def test_stok_ekle_basarili(mock_sync, mock_app_data):
    controller = StokController(mock_app_data)
    yeni_kayit = {
        "cinsi": "UPN100",
        "stok_boyu": 6000,
        "adet": 20,
        "kalite": "S235JR",
        "fiyat_m": "30,5"
    }
    hatalar = controller.stok_ekle(yeni_kayit)
    assert hatalar == []
    assert len(mock_app_data["stok"]) == 3
    assert mock_app_data["stok"][-1]["cinsi"] == "UPN100"
    assert mock_app_data["stok"][-1]["fiyat_m"] == 30.5
    mock_sync.assert_called_once()

def test_stok_ekle_hatali(mock_app_data):
    controller = StokController(mock_app_data)
    hatali_kayit = {
        "cinsi": "",  # Cinsi boş
        "stok_boyu": -100,  # Negatif boy
        "adet": 0
    }
    hatalar = controller.stok_ekle(hatali_kayit)
    assert len(hatalar) > 0
    assert len(mock_app_data["stok"]) == 2  # Eklenme olmamalı

@patch("controllers.stok_controller.sync_stok")
def test_stok_guncelle(mock_sync, mock_app_data):
    controller = StokController(mock_app_data)
    
    # Başarılı güncelleme
    err = controller.stok_guncelle(0, "adet", 15)
    assert err is None
    assert mock_app_data["stok"][0]["adet"] == 15
    mock_sync.assert_called()
    
    # Hatalı güncelleme (negatif adet)
    err = controller.stok_guncelle(0, "adet", -5)
    assert err is not None
    assert mock_app_data["stok"][0]["adet"] == 15  # Değişmemeli

@patch("controllers.stok_controller.sync_stok")
def test_stok_sil(mock_sync, mock_app_data):
    controller = StokController(mock_app_data)
    
    silinen = controller.stok_sil([0])
    assert silinen == 1
    assert len(mock_app_data["stok"]) == 1
    assert mock_app_data["stok"][0]["cinsi"] == "HEA100"
    mock_sync.assert_called_once()

@patch("controllers.stok_controller.sync_stok")
@patch("controllers.stok_controller.yedek_al")
def test_stok_temizle(mock_yedek, mock_sync, mock_app_data):
    controller = StokController(mock_app_data)
    controller.stok_temizle()
    assert len(mock_app_data["stok"]) == 0
    mock_sync.assert_called_once()
    mock_yedek.assert_called_once_with("temizle_oncesi")

def test_profil_ve_kalite_listesi(mock_app_data):
    controller = StokController(mock_app_data)
    profiller = controller.profil_listesi()
    kaliteler = controller.kalite_listesi()
    
    assert "IPE200" in profiller
    assert "HEA100" in profiller
    assert "S235JR" in kaliteler
    assert "S275JR" in kaliteler

@patch("controllers.stok_controller.save_stok_excel")
def test_excel_export(mock_save, mock_app_data):
    controller = StokController(mock_app_data)
    res = controller.excel_export()
    assert res.endswith(".xlsx")
    mock_save.assert_called_once()

@patch("controllers.stok_controller.load_stok_excel_from")
@patch("controllers.stok_controller.sync_stok")
def test_excel_yukle(mock_sync, mock_load, mock_app_data):
    controller = StokController(mock_app_data)
    mock_load.return_value = [{"cinsi": "TEST", "stok_boyu": 6000, "adet": 5}]
    
    eklenen, hatalar = controller.excel_yukle("test.xlsx", mod="ekle")
    assert eklenen == 1
    assert hatalar == []
    
    mock_load.side_effect = Exception("File read error")
    eklenen, hatalar = controller.excel_yukle("test.xlsx", mod="ekle")
    assert eklenen == 0
    assert "File read error" in hatalar[0]

def test_stok_guncelle_hatali_tipler(mock_app_data):
    controller = StokController(mock_app_data)
    # Geçersiz alan adı güncellemesi sorun yaratmaz ama value error olursa:
    err = controller.stok_guncelle(0, "stok_boyu", 0)
    assert "sıfır/negatif olamaz" in err
    
    err = controller.stok_guncelle(0, "fiyat_m", -10)
    assert "negatif olamaz" in err
    
    err = controller.stok_guncelle(0, "stok_boyu", "xyz")
    assert "geçersiz değer" in err

class MockUndoStack:
    def __init__(self):
        self.cmds = []
    def push(self, cmd):
        self.cmds.append(cmd)

@patch("frontend.commands.StokEkleCommand")
@patch("frontend.state.signals.get_signals")
def test_stok_ekle_undo(mock_sigs, mock_cmd, mock_app_data):
    controller = StokController(mock_app_data)
    stack = MockUndoStack()
    valid_record = {"cinsi": "XYZ", "stok_boyu": 6000, "adet": 1, "kalite": "S235JR"}
    controller.stok_ekle(valid_record, undo_stack=stack)
    assert len(stack.cmds) == 1
