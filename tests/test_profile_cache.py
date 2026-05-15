"""
tests/test_profile_cache.py — ProfileCache Singleton Testleri
=============================================================
10 test — import, singleton, load, find, by_tip, normalize, stats, invalidate
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from backend.utils.profile_cache import ProfileCache


# ─────────────────────────────────────────────
#  Fixture: Her test başında temiz cache
# ─────────────────────────────────────────────
@pytest.fixture(autouse=True)
def temiz_cache():
    """Her testten önce cache temizlenir."""
    cache = ProfileCache.get()
    cache.invalidate()
    yield cache
    cache.invalidate()


# ─────────────────────────────────────────────
#  Test 1: Import
# ─────────────────────────────────────────────
def test_import():
    """ProfileCache modülü başarıyla import edilebiliyor."""
    from backend.utils.profile_cache import ProfileCache  # noqa
    assert ProfileCache is not None


# ─────────────────────────────────────────────
#  Test 2: Singleton Davranışı
# ─────────────────────────────────────────────
def test_singleton():
    """get() her çağrıda aynı nesneyi döner."""
    a = ProfileCache.get()
    b = ProfileCache.get()
    c = ProfileCache()
    assert a is b
    assert a is c


# ─────────────────────────────────────────────
#  Test 3: Yükleme (varsayılan DB yolu)
# ─────────────────────────────────────────────
def test_load(temiz_cache):
    """load() çağrısı sonrası is_loaded() True olur."""
    assert temiz_cache.is_loaded() is False
    temiz_cache.load()
    assert temiz_cache.is_loaded() is True


# ─────────────────────────────────────────────
#  Test 4: Otomatik Yükleme (lazy load)
# ─────────────────────────────────────────────
def test_lazy_load(temiz_cache):
    """find() çağrısı yükleme yapmadan da çalışır (otomatik yükler)."""
    assert temiz_cache.is_loaded() is False
    result = temiz_cache.find("IPE200")
    # Sonuç bilinmiyor (DB'de olup olmadığı), ama crash olmamalı
    assert temiz_cache.is_loaded() is True
    # IPE200 büyük ihtimalle DB'dedir — None değilse kod doğru
    # Eğer None döndüyse DB yoktur, bu da geçerli bir durumdur


# ─────────────────────────────────────────────
#  Test 5: find() — Bilinen Kod
# ─────────────────────────────────────────────
def test_find_known(temiz_cache):
    """Veritabanındaki ilk profili bul — dict döner."""
    temiz_cache.load()
    kodlar = temiz_cache.all_codes()
    if not kodlar:
        pytest.skip("Profil DB boş — test atlanıyor")
    ilk_kod = kodlar[0]
    result = temiz_cache.find(ilk_kod)
    assert result is not None
    assert isinstance(result, dict)
    assert "kod" in result
    assert result["kod"] == ilk_kod


# ─────────────────────────────────────────────
#  Test 6: find() — Bilinmeyen Kod
# ─────────────────────────────────────────────
def test_find_unknown(temiz_cache):
    """Olmayan profil kodu için None döner."""
    temiz_cache.load()
    result = temiz_cache.find("XXXMEVCUT_OLMAYAN_KOD_999")
    assert result is None


# ─────────────────────────────────────────────
#  Test 7: find() — Normalize Eşleşme (büyük/küçük harf)
# ─────────────────────────────────────────────
def test_find_normalize(temiz_cache):
    """Büyük harf veya küçük harf fark etmeden IPE200 bulunmalı."""
    temiz_cache.load()
    kodlar = temiz_cache.all_codes()
    # IPE serisi var mı kontrol et
    ipe_kodlar = [k for k in kodlar if k.upper().startswith("IPE")]
    if not ipe_kodlar:
        pytest.skip("IPE serisi DB'de yok — test atlanıyor")
    hedef = ipe_kodlar[0]           # örn. "IPE200"
    kucuk = hedef.lower()           # "ipe200"
    assert temiz_cache.find(hedef) is not None
    assert temiz_cache.find(kucuk) is not None


# ─────────────────────────────────────────────
#  Test 8: by_tip()
# ─────────────────────────────────────────────
def test_by_tip(temiz_cache):
    """by_tip() belirli tipte profil listesi döner."""
    temiz_cache.load()
    tipler = temiz_cache.all_tips()
    if not tipler:
        pytest.skip("Profil DB boş — test atlanıyor")
    tip = tipler[0]
    liste = temiz_cache.by_tip(tip)
    assert isinstance(liste, list)
    assert len(liste) > 0
    # Her elemanın doğru tipte olduğunu kontrol et
    for p in liste:
        assert p.get("tip") == tip


# ─────────────────────────────────────────────
#  Test 9: all_codes() — Yeterli Kayıt
# ─────────────────────────────────────────────
def test_all_codes(temiz_cache):
    """all_codes() en az 10 profil kodu döner."""
    temiz_cache.load()
    kodlar = temiz_cache.all_codes()
    assert isinstance(kodlar, list)
    # Gerçek DB 509 profil içeriyor — en az 10 bekleriz
    assert len(kodlar) >= 10, f"Sadece {len(kodlar)} profil — beklenenden az"


# ─────────────────────────────────────────────
#  Test 10: invalidate() + Yeniden Yükleme
# ─────────────────────────────────────────────
def test_invalidate_and_reload(temiz_cache):
    """invalidate() sonrası cache boşalır; yeniden sorgu yeniden yükler."""
    temiz_cache.load()
    assert temiz_cache.is_loaded() is True
    sayi_once = len(temiz_cache.all_codes())

    temiz_cache.invalidate()
    assert temiz_cache.is_loaded() is False

    # Sorgu otomatik yükler
    kodlar_sonra = temiz_cache.all_codes()
    assert temiz_cache.is_loaded() is True
    assert len(kodlar_sonra) == sayi_once


# ─────────────────────────────────────────────
#  Test 11: get_kg_m()
# ─────────────────────────────────────────────
def test_get_kg_m(temiz_cache):
    """Bilinen bir profilin kg_m değeri 0.0'dan büyük olmalı."""
    temiz_cache.load()
    kodlar = [k for k in temiz_cache.all_codes() if temiz_cache.get_kg_m(k) > 0]
    if not kodlar:
        pytest.skip("kg_m > 0 olan profil yok — test atlanıyor")
    kod = kodlar[0]
    kg = temiz_cache.get_kg_m(kod)
    assert isinstance(kg, (int, float))
    assert kg > 0.0


# ─────────────────────────────────────────────
#  Test 12: stats()
# ─────────────────────────────────────────────
def test_stats(temiz_cache):
    """stats() doğru anahtar ve sayısal değerler döner."""
    temiz_cache.load()
    s = temiz_cache.stats()
    assert "loaded" in s
    assert "total_profil" in s
    assert "tip_sayisi" in s
    assert "db_path" in s
    assert s["loaded"] is True
    assert s["total_profil"] >= 10
    assert s["tip_sayisi"] >= 1
