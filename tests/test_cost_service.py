"""tests/test_cost_service.py — CostService Testleri"""

def test_cost_service_import():
    """CostService import ediliyor mu?"""
    from backend.core.business.cost_service import CostService, MaliyetSonucu
    assert CostService is not None
    assert MaliyetSonucu is not None

def test_stok_maliyet_hesaplama():
    """Stok maliyeti doğru hesaplanıyor mu?"""
    from backend.core.business.cost_service import CostService

    service = CostService()
    stok = [
        {"cinsi": "IPE200", "stok_boyu": 6000, "adet": 10, "fiyat_m": 50.0}
    ]

    sonuclar = service.hesapla_stok_maliyet(stok)

    assert len(sonuclar) == 1
    assert sonuclar[0].profil == "IPE200"
    assert sonuclar[0].toplam_m == 60.0  # 6m * 10
    assert sonuclar[0].toplam_maliyet == 3000.0  # 60m * 50₺

def test_kar_marji():
    """Kâr marjı doğru hesaplanıyor mu?"""
    from backend.core.business.cost_service import CostService

    service = CostService()

    # %20 kâr
    marj = service.kar_marji_hesapla(maliyet=80, satis_fiyat=100)
    assert abs(marj - 20.0) < 0.01

    # %0 kâr
    marj = service.kar_marji_hesapla(maliyet=100, satis_fiyat=100)
    assert marj == 0.0

    # Zarar (negatif kâr)
    marj = service.kar_marji_hesapla(maliyet=120, satis_fiyat=100)
    assert marj == 0.0  # Negatif marj 0 olarak döner

if __name__ == "__main__":
    test_cost_service_import()
    test_stok_maliyet_hesaplama()
    test_kar_marji()
    print("✅ Tüm CostService testleri başarılı!")
