import pytest
from controllers.stok_controller import StokController
from controllers.parca_controller import ParcaController
from controllers.optimizasyon_controller import OptimizasyonController

def test_uc_tan_uca_entegrasyon_senaryosu():
    # Boş bir state ile başlayalım
    app_data = {
        "stok": [],
        "parcalar": [],
        "proje": {"proje_ismi": "Entegrasyon Testi"}
    }
    
    stok_ctrl = StokController(app_data)
    parca_ctrl = ParcaController(app_data)
    opt_ctrl = OptimizasyonController(app_data)
    
    # 1. Stok Ekle
    hedef_stok = {
        "cinsi": "TEST_PROFIL",
        "stok_boyu": 6000,
        "adet": 2,
        "kalite": "S235JR",
        "fiyat_m": 50.0
    }
    stok_hatalar = stok_ctrl.stok_ekle(hedef_stok)
    assert not any(not h.startswith("⚠") for h in stok_hatalar)
    assert len(stok_ctrl.stok_listesi_al()) == 1
    
    # 2. Parça Ekle (Toplam: 3000 + 3000 + 4000 = 10000mm) 
    # 2 adet 6000mm çubuğa sığması lazım (6000+6000 = 12000mm)
    parcalar = [
        {"poz": "P1", "cinsi": "TEST_PROFIL", "uzunluk": 3000, "adet": 2, "kalite": "S235JR"},
        {"poz": "P2", "cinsi": "TEST_PROFIL", "uzunluk": 4000, "adet": 1, "kalite": "S235JR"}
    ]
    for p in parcalar:
        hatalar = parca_ctrl.parca_ekle(p)
        assert not any(not h.startswith("⚠") for h in hatalar)
    
    assert len(parca_ctrl.parca_listesi_al()) == 2
    
    # 3. Optimizasyon Yap
    secimler = {
        "TEST_PROFIL": {
            "S235JR": {
                "stok_list": opt_ctrl.stok_ozeti("TEST_PROFIL", "S235JR"),  # [(6000, 2)]
                "std_boy": 6000,
                "fiyat_m": 50.0
            }
        }
    }
    
    yeni_sonuclar, hata = opt_ctrl.optimize(secimler, fire_payi=0, min_fire=0, strateji="buyuk_once")
    
    assert hata is None
    assert "TEST_PROFIL" in yeni_sonuclar
    
    sonuc = yeni_sonuclar["TEST_PROFIL"]
    assert len(sonuc) == 2  # 2 çubuk kullanılmış olmalı
    
    # İlk çubuk (4000)
    # İkinci çubuk (3000 + 3000 = 6000)
    kesilen_uzunluklar = [k[0] for c in sonuc for k in c["kesimler"]]
    assert sorted(kesilen_uzunluklar) == [3000, 3000, 4000]
    
    # 4. Stok Güncelleme
    # Kaydedildikten sonra stoktan miktarlar düşmeli
    degisiklik, mesaj = opt_ctrl.stok_guncelle_kayit_sonrasi()
    assert degisiklik == True
    
    # Başlangıçta 2 çubuk vardı, 2'si kullanıldı. Adet 0 olmalı.
    stok_list = stok_ctrl.stok_listesi_al()
    assert stok_list[0][1]["adet"] == 0
