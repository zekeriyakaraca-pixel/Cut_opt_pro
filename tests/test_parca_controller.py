import pytest
from unittest.mock import patch
from controllers.parca_controller import ParcaController

def test_parca_listesi_al_filtreleme(mock_app_data):
    controller = ParcaController(mock_app_data)
    
    sonuc = controller.parca_listesi_al()
    assert len(sonuc) == 2
    
    sonuc = controller.parca_listesi_al(profil_filtre="IPE200")
    assert len(sonuc) == 1
    
    sonuc = controller.parca_listesi_al(arama="P2")
    assert len(sonuc) == 1
    assert sonuc[0][1]["cinsi"] == "HEA100"

def test_stok_boylari_sorgusu(mock_app_data):
    controller = ParcaController(mock_app_data)
    boylar = controller.stok_boylari("IPE200")
    assert boylar == [6000]

@patch("controllers.parca_controller.save_data")
def test_parca_ekle_basarili(mock_save, mock_app_data):
    controller = ParcaController(mock_app_data)
    yeni_kayit = {
        "poz": "P3",
        "cinsi": "IPE200",
        "uzunluk": 1500,
        "adet": 5,
        "kalite": "S235JR"
    }
    hatalar = controller.parca_ekle(yeni_kayit)
    
    # ⚠ Uyarılar gelebilir (Örn: stokta IPE200 6000 var, 1500 ekliyoruz ama fire vs durumu) 
    # Ancak string ⚠ ile başlıyorsa başarı kabul ediliyor
    assert not any(not h.startswith("⚠") for h in hatalar)
    assert len(mock_app_data["parcalar"]) == 3
    mock_save.assert_called_once()

def test_parca_ekle_hatali(mock_app_data):
    controller = ParcaController(mock_app_data)
    hatali = {
        "poz": "",
        "cinsi": "",
        "uzunluk": 0,
        "adet": 0
    }
    hatalar = controller.parca_ekle(hatali)
    assert len(hatalar) > 0
    assert len(mock_app_data["parcalar"]) == 2

@patch("controllers.parca_controller.save_data")
def test_parca_guncelle(mock_save, mock_app_data):
    controller = ParcaController(mock_app_data)
    
    err = controller.parca_guncelle(0, "uzunluk", 2000)
    assert err is None
    assert mock_app_data["parcalar"][0]["uzunluk"] == 2000
    mock_save.assert_called()
    
    err = controller.parca_guncelle(0, "uzunluk", -10)
    assert err is not None

@patch("controllers.parca_controller.save_data")
def test_parca_sil(mock_save, mock_app_data):
    controller = ParcaController(mock_app_data)
    res = controller.parca_sil([1])
    assert res == 1
    assert len(mock_app_data["parcalar"]) == 1
    assert mock_app_data["parcalar"][0]["poz"] == "P1"
    mock_save.assert_called_once()
    
class MockUndoStack:
    def __init__(self):
        self.cmds = []
    def push(self, cmd):
        self.cmds.append(cmd)

@patch("controllers.parca_controller.parca_dogrula")
@patch("frontend.commands.ParcaEkleCommand")
@patch("frontend.state.signals.get_signals")
def test_parca_ekle_undo(mock_sigs, mock_cmd, mock_dogrula, mock_app_data):
    mock_dogrula.return_value = []
    controller = ParcaController(mock_app_data)
    stack = MockUndoStack()
    valid_record = {"poz": "P_UNDO", "cinsi": "IPE200", "uzunluk": 1000, "adet": 1}
    controller.parca_ekle(valid_record, undo_stack=stack)
    assert len(stack.cmds) == 1

@patch("frontend.commands.ParcaGuncelleCommand")
@patch("frontend.state.signals.get_signals")
def test_parca_guncelle_undo(mock_sigs, mock_cmd, mock_app_data):
    controller = ParcaController(mock_app_data)
    stack = MockUndoStack()
    controller.parca_guncelle(0, "uzunluk", 1500, undo_stack=stack)
    assert len(stack.cmds) == 1

@patch("frontend.commands.ParcaSilCommand")
@patch("frontend.state.signals.get_signals")
def test_parca_sil_undo(mock_sigs, mock_cmd, mock_app_data):
    controller = ParcaController(mock_app_data)
    stack = MockUndoStack()
    controller.parca_sil([0], undo_stack=stack)
    assert len(stack.cmds) == 1

def test_parca_guncelle_hatali_tipler(mock_app_data):
    controller = ParcaController(mock_app_data)
    err = controller.parca_guncelle(0, "uzunluk", -10)
    assert "sıfır/negatif olamaz" in err
    
    err = controller.parca_guncelle(0, "adet", 0)
    assert "sıfır/negatif olamaz" in err
    
    err = controller.parca_guncelle(0, "uzunluk", "abc")
    assert "geçersiz değer" in err

@patch("controllers.parca_controller.save_data")
@patch("controllers.parca_controller.yedek_al")
def test_parca_temizle(mock_yedek, mock_save, mock_app_data):
    controller = ParcaController(mock_app_data)
    controller.parca_temizle()
    assert len(mock_app_data["parcalar"]) == 0
    mock_save.assert_called_once()
    mock_yedek.assert_called_once_with("temizle_oncesi")

def test_parca_listesi_siralama(mock_app_data):
    controller = ParcaController(mock_app_data)
    
    # Uzunluğa göre
    sonuc = controller.parca_listesi_al(siralama="uzunluk", siralama_yon="desc")
    assert sonuc[0][1]["uzunluk"] == 3000
    
    # Cinsiye göre
    sonuc = controller.parca_listesi_al(siralama="cinsi", siralama_yon="asc")
    assert len(sonuc) == 2

@patch("controllers.parca_controller.parse_xlsx")
@patch("controllers.parca_controller.save_data")
def test_excel_yukle(mock_save, mock_parse, mock_app_data):
    controller = ParcaController(mock_app_data)
    mock_parse.return_value = [{"poz": "EXT", "cinsi": "TEST", "uzunluk": 100, "adet": 1}]
    
    eklenen, hatalar = controller.excel_yukle("test.xlsx")
    assert eklenen == 1
    assert "EXT" == mock_app_data["parcalar"][-1]["poz"]
    mock_save.assert_called_once()

