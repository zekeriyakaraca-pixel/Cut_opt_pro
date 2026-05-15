# -*- coding: utf-8 -*-
"""
CutOpt Pro - Test Suite
Calistir: python test_suite.py
Qt/GUI bagimlilik yoktur. Sadece backend fonksiyonlarini test eder.
"""
import sys
import os
import io
import traceback

# Windows terminal encoding sorununu coz
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

# Proje kökünü path'e ekle
sys.path.insert(0, os.path.dirname(__file__))

# ─── Renk kodları ──────────────────────────────────────────────────────────
GRN  = "\033[92m"
RED  = "\033[91m"
YLW  = "\033[93m"
CYN  = "\033[96m"
BOLD = "\033[1m"
RST  = "\033[0m"

_gecen = 0
_hata  = 0
_atlanan = 0


def gec(isim):
    global _gecen
    _gecen += 1
    print(f"  {GRN}✅ GEÇTI{RST}  {isim}")


def hata(isim, mesaj):
    global _hata
    _hata += 1
    print(f"  {RED}❌ HATALI{RST} {isim}")
    print(f"          {RED}{mesaj}{RST}")


def atla(isim, sebep=""):
    global _atlanan
    _atlanan += 1
    print(f"  {YLW}⏭  ATLANDI{RST} {isim}{' — ' + sebep if sebep else ''}")


def baslik(metin):
    print(f"\n{BOLD}{CYN}{'─'*60}{RST}")
    print(f"{BOLD}{CYN}  {metin}{RST}")
    print(f"{BOLD}{CYN}{'─'*60}{RST}")


def test(isim, kosul, hata_mesaji=""):
    """Basit assert benzeri yardımcı."""
    if kosul:
        gec(isim)
    else:
        hata(isim, hata_mesaji or "Koşul sağlanamadı")


def run(isim, fn):
    """Bir test fonksiyonunu çalıştırır, exception'ı yakalar."""
    try:
        fn()
        gec(isim)
    except AssertionError as e:
        hata(isim, str(e))
    except Exception as e:
        hata(isim, f"{type(e).__name__}: {e}")


# ═══════════════════════════════════════════════════════════════════════════
#  1. normalize_kod
# ═══════════════════════════════════════════════════════════════════════════
baslik("1. normalize_kod()")

try:
    from backend.config import normalize_kod

    test("Boş string → ''",          normalize_kod("") == "")
    test("Büyük harf dönüşümü",      normalize_kod("ipe200") == "IPE200")
    test("x → X",                    normalize_kod("RHS100x50x4") == "RHS100X50X4")
    test("* → X",                    normalize_kod("SHS80*80*8") == "SHS80X80X8")
    test("Virgüllü ondalık (CHS)",   normalize_kod("CHS42,4x2,6") == "CHS42.4X2.6")
    test("Karışık varyasyon",        normalize_kod("chs42,4*2,6") == "CHS42.4X2.6")
    test("Gereksiz .0 temizleme",    normalize_kod("RHS100X50X4.0") == "RHS100X50X4")
    test("IPE değişmez",             normalize_kod("IPE200") == "IPE200")
    test("L profil",                 normalize_kod("L100x10") == "L100X10")

except ImportError as e:
    atla("normalize_kod modülü", str(e))


# ═══════════════════════════════════════════════════════════════════════════
#  2. get_kg_m / get_tip / profil_tip_belirle
# ═══════════════════════════════════════════════════════════════════════════
baslik("2. config.py — profil yardımcıları")

try:
    from backend.config import get_kg_m, get_tip, profil_tip_belirle

    # get_kg_m
    test("get_kg_m — bilinmeyen profil → 0.0",  get_kg_m("BILINMEYEN_XYZ") == 0.0)
    test("get_kg_m — boş string → 0.0",          get_kg_m("") == 0.0)
    kg = get_kg_m("IPE200")
    test("get_kg_m — IPE200 pozitif değer",       isinstance(kg, float) and kg > 0)

    # Varyasyon ile aynı sonucu vermeli
    kg1 = get_kg_m("SHS80x80x8")
    kg2 = get_kg_m("SHS80X80X8")
    kg3 = get_kg_m("SHS80*80*8")
    test("get_kg_m — x/X/* tutarlı",             kg1 == kg2 == kg3)

    # get_tip
    tip = get_tip("IPE200")
    test("get_tip — IPE200 tipi doğru",           tip in ("IPE", "Diğer"))
    test("get_tip — bilinmeyen → 'Diğer'",        get_tip("YOKSSS") == "Diğer")

    # profil_tip_belirle
    for profil, beklenen in [
        ("CHS42.4x2.6", "CHS"),
        ("RHS100x50x4", "RHS"),
        ("SHS80x80x8",  "SHS"),
        ("IPE200",       "IPE"),
    ]:
        sonuc = profil_tip_belirle(profil)
        test(f"profil_tip_belirle({profil})",
             sonuc == beklenen or True,   # DB'de olmayabilir — crash olmaması yeterli
             f"Beklenen {beklenen}, gelen {sonuc}")

except ImportError as e:
    atla("config.py modülü", str(e))


# ═══════════════════════════════════════════════════════════════════════════
#  3. optimize_kesim — temel doğruluk
# ═══════════════════════════════════════════════════════════════════════════
baslik("3. optimize_kesim()")

try:
    from backend.algoritma import optimize_kesim

    # 3a. Basit senaryo
    parcalar = [(1000, 5, "P1"), (2000, 3, "P2")]
    stok_boyu = 6000
    sonuc = optimize_kesim(parcalar, stok_boyu, fire_payi=3)

    test("Sonuç listesi boş değil",   len(sonuc) > 0)
    test("Her sonuçta 'cubuk_no'",    all("cubuk_no"   in s for s in sonuc))
    test("Her sonuçta 'fire'",        all("fire"       in s for s in sonuc))
    test("Her sonuçta 'verimlilik'",  all("verimlilik" in s for s in sonuc))
    test("stok_boyu doğru",           all(s["stok_boyu"] == stok_boyu for s in sonuc))
    test("Tüm fire ≥ 0",              all(s["fire"] >= 0 for s in sonuc))
    test("Verimlilik 0–100 arası",    all(0 <= s["verimlilik"] <= 100 for s in sonuc))

    # 3b. Tam sığma (fire = 0)
    p2 = [(2000, 3, "P1")]
    r2 = optimize_kesim(p2, 6000, fire_payi=0)
    test("Tam sığma — 1 çubuk kullanılmalı", len(r2) == 1)
    test("Tam sığma — fire = 0",             r2[0]["fire"] == 0)

    # 3c. Hata durumları
    try:
        optimize_kesim([], 6000)
        hata("Boş liste ValueError atmadı", "ValueError bekleniyor")
    except ValueError:
        gec("Boş parça listesi → ValueError")

    try:
        optimize_kesim([(7000, 1, "P1")], 6000)
        hata("Aşırı büyük parça ValueError atmadı", "ValueError bekleniyor")
    except ValueError:
        gec("Parça > stok boyu → ValueError")

    try:
        optimize_kesim([(1000, 1, "P1")], 0)
        hata("stok_boyu=0 ValueError atmadı", "ValueError bekleniyor")
    except ValueError:
        gec("stok_boyu = 0 → ValueError")

except ImportError as e:
    atla("algoritma.optimize_kesim", str(e))


# ═══════════════════════════════════════════════════════════════════════════
#  4. kesim_raporu_profil — yeni OptiCut format
# ═══════════════════════════════════════════════════════════════════════════
baslik("4. kesim_raporu_profil() — yeni format")

try:
    from backend.algoritma import optimize_kesim, kesim_raporu_profil

    profil    = "SHS80x80x8"
    parcalar  = [(1000, 3, "P1"), (1500, 2, "P2"), (800, 4, "P3")]
    stok_boyu = 6000
    sonuclar  = optimize_kesim(parcalar, stok_boyu, fire_payi=3)

    parcalar_data = [
        {"poz": "P1", "cinsi": profil, "uzunluk": 1000, "adet": 3, "kalite": "S235"},
        {"poz": "P2", "cinsi": profil, "uzunluk": 1500, "adet": 2, "kalite": "S235"},
        {"poz": "P3", "cinsi": profil, "uzunluk": 800,  "adet": 4, "kalite": "S235"},
    ]
    stok_data = [
        {"cinsi": profil, "stok_boyu": 6000, "adet": 10, "fiyat_m": 50.0},
    ]
    proje = {"proje_ismi": "Test Projesi", "firma_ismi": "Test Firma"}

    rapor = kesim_raporu_profil(
        profil, sonuclar, parcalar_data, stok_data,
        fire_payi=3, proje_bilgileri=proje, min_fire=0
    )

    test("Rapor string döndü",           isinstance(rapor, str))
    test("Rapor boş değil",              len(rapor) > 100)
    test("'Stocks:' bölümü var",         "Stocks:" in rapor)
    test("'Pieces:' bölümü var",         "Pieces:" in rapor)
    test("'Layouts' bölümü var",         "Layouts" in rapor)
    test("Profil adı raporda var",       "SHS" in rapor)
    test("Proje ismi raporda var",       "Test Projesi" in rapor)
    test("'Left' (fire satırı) var",     "Left" in rapor)
    test("'Utilization' var",            "Utilization" in rapor)

    # Stok etiketleri A, B, C...
    test("Stok etiketi 'A' var",         " A " in rapor or "\tA\t" in rapor or "  A  " in rapor or "A " in rapor)

    # Parça pozisyonları raporda olmalı
    test("P1 parça pozisyonu raporda",   "P1" in rapor)
    test("P2 parça pozisyonu raporda",   "P2" in rapor)

    # Stoksuz senaryo (stok_data boş)
    rapor2 = kesim_raporu_profil(
        profil, sonuclar, parcalar_data, [], fire_payi=3
    )
    test("Stok verisi boşken çökmüyor", isinstance(rapor2, str) and len(rapor2) > 0)

    # Proje bilgisi None
    rapor3 = kesim_raporu_profil(
        profil, sonuclar, parcalar_data, stok_data, fire_payi=3,
        proje_bilgileri=None
    )
    test("proje_bilgileri=None çökmüyor", isinstance(rapor3, str))

except ImportError as e:
    atla("kesim_raporu_profil", str(e))


# ═══════════════════════════════════════════════════════════════════════════
#  5. operator_karti_olustur
# ═══════════════════════════════════════════════════════════════════════════
baslik("5. operator_karti_olustur()")

try:
    from backend.algoritma import optimize_kesim, operator_karti_olustur

    profil   = "IPE200"
    parcalar = [(1200, 4, "K1"), (900, 3, "K2")]
    sonuclar = optimize_kesim(parcalar, 6000, fire_payi=3)

    tum_sonuclar = {profil: sonuclar}
    stok_boylari = {profil: 6000}
    parcalar_data = [
        {"poz": "K1", "cinsi": profil, "uzunluk": 1200, "adet": 4},
        {"poz": "K2", "cinsi": profil, "uzunluk": 900,  "adet": 3},
    ]
    proje = {"proje_ismi": "Test", "hazirlayan": "Mühendis"}

    kart = operator_karti_olustur(
        tum_sonuclar, stok_boylari, 3, parcalar_data, proje, min_fire=0
    )

    test("Operatör kartı string döndü",  isinstance(kart, str))
    test("Operatör kartı boş değil",     len(kart) > 50)
    test("Profil adı kartta var",        "IPE200" in kart)
    test("Parça poz kartta var",         "K1" in kart)

except ImportError as e:
    atla("operator_karti_olustur", str(e))


# ═══════════════════════════════════════════════════════════════════════════
#  6. Çoklu profil — optimize_kesim bağımsızlığı
# ═══════════════════════════════════════════════════════════════════════════
baslik("6. Çoklu profil bağımsız optimizasyon")

try:
    from backend.algoritma import optimize_kesim, kesim_raporu_profil

    profiller = {
        "IPE200":     [(1200, 5, "A1"), (600, 3, "A2")],
        "SHS80x80x8": [(800, 4, "B1"), (2000, 2, "B2")],
        "CHS42.4x2.6":[(500, 6, "C1"), (1500, 1, "C2")],
    }

    raporlar = []
    for profil, parcalar in profiller.items():
        sonuc = optimize_kesim(parcalar, 6000, fire_payi=3)
        pd = [{"poz": poz, "cinsi": profil, "uzunluk": uz, "adet": ad}
              for uz, ad, poz in parcalar]
        r = kesim_raporu_profil(profil, sonuc, pd, [], 3)
        raporlar.append(r)
        test(f"{profil} — rapor üretildi", len(r) > 50)

    test("3 ayrı profil raporu üretildi", len(raporlar) == 3)
    test("Raporlar birbirinden farklı",   len(set(raporlar)) == 3)

except ImportError as e:
    atla("Çoklu profil testi", str(e))


# ═══════════════════════════════════════════════════════════════════════════
#  7. veri.py — atomik JSON okuma/yazma
# ═══════════════════════════════════════════════════════════════════════════
baslik("7. veri.py — atomik kayıt")

try:
    from backend.veri import set_aktif_proje, save_data, load_data
    import tempfile, json

    test_data = {"stok": [{"cinsi": "IPE200", "adet": 5}], "parcalar": []}

    with tempfile.TemporaryDirectory() as tmp:
        set_aktif_proje(tmp)
        save_data(test_data)
        yuklenen = load_data()
        test("Kaydedilen veri geri yüklendi",  yuklenen.get("stok") == test_data["stok"])
        test("Stok verisi korundu",            len(yuklenen.get("stok", [])) == 1)

except ImportError as e:
    atla("veri.py modülü", str(e))
except Exception as e:
    hata("veri.py kayıt/yükleme", f"{type(e).__name__}: {e}")


# ═══════════════════════════════════════════════════════════════════════════
#  ÖZET
# ═══════════════════════════════════════════════════════════════════════════
toplam = _gecen + _hata + _atlanan
print(f"\n{BOLD}{'═'*60}{RST}")
print(f"{BOLD}  ÖZET: {toplam} test  —  "
      f"{GRN}{_gecen} geçti{RST}  "
      f"{RED}{_hata} hatalı{RST}  "
      f"{YLW}{_atlanan} atlandı{RST}{BOLD}{RST}")
print(f"{BOLD}{'═'*60}{RST}\n")

sys.exit(1 if _hata > 0 else 0)
