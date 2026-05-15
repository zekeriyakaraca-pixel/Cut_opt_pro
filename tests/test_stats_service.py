"""tests/test_stats_service.py — StatsService Testleri"""

def test_stats_service_import():
    """StatsService import ediliyor mu?"""
    from backend.core.business.stats_service import StatsService, ProjeIstatistikleri
    assert StatsService is not None
    assert ProjeIstatistikleri is not None

def test_profil_dagilimi():
    """Profil dağılımı doğru hesaplanıyor mu?"""
    from backend.core.business.stats_service import StatsService

    service = StatsService()
    stok = [
        {"cinsi": "IPE200", "adet": 10},
        {"cinsi": "IPE200", "adet": 5},
        {"cinsi": "SHS80X80X8", "adet": 20},
        {"cinsi": "CHS42.4X2.6", "adet": 3},
    ]

    dagilim = service.profil_dagilimi_hesapla(stok)

    assert dagilim["SHS80X80X8"] == 20
    assert dagilim["IPE200"] == 15
    assert dagilim["CHS42.4X2.6"] == 3

def test_istatistik_hesaplama():
    """İstatistikler doğru hesaplanıyor mu?"""
    from backend.core.business.stats_service import StatsService

    service = StatsService()
    data = {
        "stok": [
            {"cinsi": "IPE200", "adet": 10, "stok_boyu": 6000, "fiyat_m": 50.0}
        ],
        "parcalar": [
            {"poz": "P1", "adet": 5},
            {"poz": "P2", "adet": 3}
        ]
    }

    stats = service.hesapla(data)

    assert stats.toplam_stok_cubuk == 10
    assert stats.toplam_parca == 2
    assert stats.toplam_parca_adet == 8
    assert "IPE200" in stats.profil_dagilimi

if __name__ == "__main__":
    test_stats_service_import()
    test_profil_dagilimi()
    test_istatistik_hesaplama()
    print("✅ Tüm StatsService testleri başarılı!")
