"""tests/test_batch_service.py — BatchService Testleri"""

import tempfile
import os

def test_batch_service_import():
    """BatchService import ediliyor mu?"""
    from backend.core.business.batch_service import BatchService
    assert BatchService is not None

def test_csv_okuma():
    """CSV dosyası doğru okunuyor mu?"""
    from backend.core.business.batch_service import BatchService

    service = BatchService()

    # Geçici CSV oluştur
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
        f.write("cinsi,stok_boyu,adet,fiyat_m,kalite\n")
        f.write("IPE200,6000,10,50.0,S235JR\n")
        f.write("SHS80X80X8,12000,5,75.5,S275JR\n")
        csv_path = f.name

    try:
        satirlar, hatalar = service.csv_oku(csv_path, tip="stok")

        assert len(hatalar) == 0
        assert len(satirlar) == 2
        assert satirlar[0]["cinsi"] == "IPE200"
        assert satirlar[0]["adet"] == 10
        assert satirlar[1]["stok_boyu"] == 12000

    finally:
        os.unlink(csv_path)

def test_bulk_delete():
    """Toplu silme doğru çalışıyor mu?"""
    from backend.core.business.batch_service import BatchService

    service = BatchService()

    data = ["A", "B", "C", "D", "E"]
    indices = [1, 3]  # "B" ve "D"

    silinen = service.bulk_delete_indices(data, indices)

    assert len(data) == 3
    assert data == ["A", "C", "E"]
    assert len(silinen) == 2
    assert silinen[0][1] == "B"
    assert silinen[1][1] == "D"

if __name__ == "__main__":
    test_batch_service_import()
    test_csv_okuma()
    test_bulk_delete()
    print("✅ Tüm BatchService testleri başarılı!")
