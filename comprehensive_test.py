# -*- coding: utf-8 -*-
"""
CutOpt Pro - Comprehensive Integration Test
Tüm özellikleri test eder (GUI harici)
"""
import sys
import os
import io
import tempfile
import shutil
import json

# Windows terminal encoding
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(__file__))

# Renk kodları
GRN = "\033[92m"
RED = "\033[91m"
YLW = "\033[93m"
CYN = "\033[96m"
BOLD = "\033[1m"
RST = "\033[0m"

_gecen = 0
_hata = 0
_atlanan = 0

def gec(isim):
    global _gecen
    _gecen += 1
    print(f"  {GRN}✅ {isim}{RST}")

def hata(isim, mesaj):
    global _hata
    _hata += 1
    print(f"  {RED}❌ {isim}{RST}")
    print(f"     {RED}{mesaj}{RST}")

def atla(isim, sebep=""):
    global _atlanan
    _atlanan += 1
    print(f"  {YLW}⏭  {isim}{' — ' + sebep if sebep else ''}{RST}")

def baslik(metin):
    print(f"\n{BOLD}{CYN}{'─'*70}{RST}")
    print(f"{BOLD}{CYN}  {metin}{RST}")
    print(f"{BOLD}{CYN}{'─'*70}{RST}")

def test_group(grup_adi):
    def decorator(func):
        def wrapper():
            baslik(grup_adi)
            try:
                func()
            except Exception as e:
                hata(f"{grup_adi} genel hatası", f"{type(e).__name__}: {e}")
        return wrapper
    return decorator

# ═══════════════════════════════════════════════════════════════════════════
# TEST GRUPLARI
# ═══════════════════════════════════════════════════════════════════════════

@test_group("1. BACKEND CONFIG - Profil Normalize ve Database")
def test_config():
    from backend.config import normalize_kod, get_kg_m, get_tip, profil_tip_belirle, PROFIL_DB

    # Normalize testleri
    tests = [
        ("ipe200", "IPE200"),
        ("RHS100x50x4", "RHS100X50X4"),
        ("chs42,4*2,6", "CHS42.4X2.6"),
        ("SHS80X80X8.0", "SHS80X80X8"),
    ]

    for input_val, expected in tests:
        result = normalize_kod(input_val)
        if result == expected:
            gec(f"normalize_kod('{input_val}') = '{expected}'")
        else:
            hata(f"normalize_kod('{input_val}')", f"Beklenen: {expected}, Gelen: {result}")

    # Database kontrol
    if len(PROFIL_DB) > 0:
        gec(f"Profil veritabanı yüklü ({len(PROFIL_DB)} profil)")
    else:
        hata("Profil veritabanı", "Veritabanı boş veya yüklenemedi")

    # get_kg_m testi
    kg = get_kg_m("IPE200")
    if kg > 0:
        gec(f"get_kg_m('IPE200') = {kg:.2f} kg/m")
    else:
        hata("get_kg_m('IPE200')", "Geçersiz veya sıfır değer")

    # Tip belirleme
    tip = profil_tip_belirle("IPE200")
    if tip:
        gec(f"profil_tip_belirle('IPE200') = '{tip}'")
    else:
        hata("profil_tip_belirle", "Tip belirlenemedi")


@test_group("2. BACKEND ALGORITMA - Kesim Optimizasyonu")
def test_algoritma():
    from backend.algoritma import optimize_kesim, kesim_raporu_profil, operator_karti_olustur

    # Basit optimizasyon
    parcalar = [(1000, 5, "P1"), (1500, 3, "P2"), (800, 4, "P3")]
    stok_boyu = 6000

    try:
        sonuc = optimize_kesim(parcalar, stok_boyu, fire_payi=3)
        if len(sonuc) > 0:
            gec(f"optimize_kesim() başarılı ({len(sonuc)} çubuk)")
        else:
            hata("optimize_kesim()", "Sonuç listesi boş")

        # Verimlilik kontrolü
        ortalama_verim = sum(s["verimlilik"] for s in sonuc) / len(sonuc)
        if 70 <= ortalama_verim <= 100:
            gec(f"Ortalama verimlilik: {ortalama_verim:.1f}%")
        else:
            hata("Verimlilik", f"Düşük verimlilik: {ortalama_verim:.1f}%")

        # Rapor üretimi
        parcalar_data = [
            {"poz": "P1", "cinsi": "SHS80X80X8", "uzunluk": 1000, "adet": 5},
            {"poz": "P2", "cinsi": "SHS80X80X8", "uzunluk": 1500, "adet": 3},
            {"poz": "P3", "cinsi": "SHS80X80X8", "uzunluk": 800, "adet": 4},
        ]
        stok_data = [{"cinsi": "SHS80X80X8", "stok_boyu": 6000, "adet": 10}]

        rapor = kesim_raporu_profil(
            "SHS80X80X8", sonuc, parcalar_data, stok_data, fire_payi=3
        )

        if len(rapor) > 100 and "Stocks:" in rapor and "Pieces:" in rapor:
            gec("kesim_raporu_profil() üretildi")
        else:
            hata("kesim_raporu_profil()", "Rapor eksik veya hatalı")

        # Operatör kartı
        tum_sonuclar = {"SHS80X80X8": sonuc}
        stok_boylari = {"SHS80X80X8": 6000}
        kart = operator_karti_olustur(
            tum_sonuclar, stok_boylari, 3, parcalar_data, {}
        )

        if len(kart) > 50:
            gec("operator_karti_olustur() üretildi")
        else:
            hata("operator_karti_olustur()", "Kart eksik")

    except Exception as e:
        hata("optimize_kesim()", f"{type(e).__name__}: {e}")


@test_group("3. BACKEND VERI - Proje Yönetimi")
def test_veri():
    from backend import veri

    with tempfile.TemporaryDirectory() as tmpdir:
        try:
            # Yeni proje oluştur
            proje_dir = veri.yeni_proje("Test Projesi", tmpdir)
            if os.path.isdir(proje_dir):
                gec(f"yeni_proje() başarılı")
            else:
                hata("yeni_proje()", "Klasör oluşturulamadı")

            # Aktif proje ayarla
            veri.set_aktif_proje(proje_dir)
            gec("set_aktif_proje() başarılı")

            # Veri kaydet
            test_data = {
                "stok": [
                    {"cinsi": "IPE200", "stok_boyu": 6000, "adet": 10, "fiyat_m": 50.0}
                ],
                "parcalar": [
                    {"poz": "P1", "cinsi": "IPE200", "uzunluk": 1200, "adet": 5, "kalite": "S235"}
                ],
                "proje": {
                    "proje_ismi": "Test Projesi",
                    "firma_ismi": "Test Firma"
                }
            }

            veri.save_data(test_data)
            gec("save_data() başarılı")

            # Veri yükle
            yuklenen = veri.load_data()
            if yuklenen.get("stok") == test_data["stok"]:
                gec("load_data() - Stok verisi korundu")
            else:
                hata("load_data()", "Veri uyuşmazlığı")

            if yuklenen.get("parcalar") == test_data["parcalar"]:
                gec("load_data() - Parça verisi korundu")
            else:
                hata("load_data()", "Parça verisi uyuşmazlığı")

            # Proje listesi
            veri.set_aktif_proje(tmpdir)  # Parent dizini aktif yap
            projeler = veri.proje_listesi(tmpdir)
            if len(projeler) > 0:
                gec(f"proje_listesi() - {len(projeler)} proje bulundu")
            else:
                hata("proje_listesi()", "Proje listesi boş")

            # Proje yeniden adlandırma
            yeni_yol = veri.proje_yeniden_adlandir(proje_dir, "Yeni İsim")
            if os.path.isdir(yeni_yol) and "Yeni İsim" in yeni_yol:
                gec("proje_yeniden_adlandir() başarılı")
            else:
                hata("proje_yeniden_adlandir()", "Yeniden adlandırma başarısız")

        except Exception as e:
            hata("veri.py testleri", f"{type(e).__name__}: {e}")


@test_group("4. BACKEND EXCEL - Excel Import/Export")
def test_excel():
    try:
        from backend.excel_io import excel_export, excel_import

        with tempfile.TemporaryDirectory() as tmpdir:
            # Test verisi
            data = {
                "stok": [
                    {"cinsi": "IPE200", "stok_boyu": 6000, "adet": 10, "fiyat_m": 50.0}
                ],
                "parcalar": [
                    {"poz": "P1", "cinsi": "IPE200", "uzunluk": 1200, "adet": 5, "kalite": "S235"}
                ]
            }

            filepath = os.path.join(tmpdir, "test.xlsx")

            # Excel export
            excel_export(data, filepath)
            if os.path.isfile(filepath):
                gec("excel_export() - Dosya oluşturuldu")

                # Dosya boyutu kontrolü
                size = os.path.getsize(filepath)
                if size > 100:
                    gec(f"Excel dosya boyutu: {size} bytes")
                else:
                    hata("excel_export()", "Dosya çok küçük")
            else:
                hata("excel_export()", "Dosya oluşturulamadı")

            # Excel import
            imported = excel_import(filepath)
            if imported:
                if "stok" in imported or "parcalar" in imported:
                    gec("excel_import() başarılı")
                else:
                    hata("excel_import()", "Veri yapısı hatalı")
            else:
                hata("excel_import()", "İçe aktarma başarısız")

    except ImportError as e:
        atla("Excel testleri", str(e))
    except Exception as e:
        hata("Excel testleri", f"{type(e).__name__}: {e}")


@test_group("5. BACKEND PDF - PDF Export")
def test_pdf():
    try:
        from backend.pdf_export import pdf_gorsel_kesim_plani, pdf_operator_karti
        from backend.algoritma import optimize_kesim

        with tempfile.TemporaryDirectory() as tmpdir:
            # Test verisi
            parcalar = [(1000, 5, "P1"), (1500, 3, "P2")]
            sonuc = optimize_kesim(parcalar, 6000, fire_payi=3)

            tum_sonuclar = {"IPE200": sonuc}
            stok_boylari = {"IPE200": 6000}

            parcalar_data = [
                {"poz": "P1", "cinsi": "IPE200", "uzunluk": 1000, "adet": 5},
                {"poz": "P2", "cinsi": "IPE200", "uzunluk": 1500, "adet": 3},
            ]

            proje = {"proje_ismi": "Test", "firma_ismi": "Firma"}

            # Görsel kesim planı
            pdf_path1 = os.path.join(tmpdir, "kesim_plani.pdf")
            pdf_gorsel_kesim_plani(
                tum_sonuclar, stok_boylari, 3, parcalar_data,
                proje, pdf_path1
            )

            if os.path.isfile(pdf_path1):
                size = os.path.getsize(pdf_path1)
                if size > 1000:
                    gec(f"pdf_gorsel_kesim_plani() - {size} bytes")
                else:
                    hata("PDF kesim planı", "Dosya çok küçük")
            else:
                hata("pdf_gorsel_kesim_plani()", "Dosya oluşturulamadı")

            # Operatör kartı
            pdf_path2 = os.path.join(tmpdir, "operator_karti.pdf")
            pdf_operator_karti(
                tum_sonuclar, stok_boylari, 3, parcalar_data,
                proje, pdf_path2
            )

            if os.path.isfile(pdf_path2):
                size = os.path.getsize(pdf_path2)
                if size > 1000:
                    gec(f"pdf_operator_karti() - {size} bytes")
                else:
                    hata("PDF operatör kartı", "Dosya çok küçük")
            else:
                hata("pdf_operator_karti()", "Dosya oluşturulamadı")

    except ImportError as e:
        atla("PDF testleri", str(e))
    except Exception as e:
        hata("PDF testleri", f"{type(e).__name__}: {e}")


@test_group("6. BACKEND DOGRULAMA - Veri Doğrulama")
def test_dogrulama():
    try:
        from backend.dogrula import DogrulamaHatasi, stok_dogrula, parca_dogrula

        # Geçerli stok
        stok_gecerli = {
            "cinsi": "IPE200",
            "stok_boyu": 6000,
            "adet": 10,
            "fiyat_m": 50.0
        }

        try:
            stok_dogrula(stok_gecerli)
            gec("stok_dogrula() - Geçerli stok kabul edildi")
        except DogrulamaHatasi as e:
            hata("stok_dogrula()", f"Geçerli stok reddedildi: {e}")

        # Geçersiz stok (negatif adet)
        stok_gecersiz = {
            "cinsi": "IPE200",
            "stok_boyu": 6000,
            "adet": -5,
            "fiyat_m": 50.0
        }

        try:
            stok_dogrula(stok_gecersiz)
            hata("stok_dogrula()", "Geçersiz stok kabul edildi")
        except DogrulamaHatasi:
            gec("stok_dogrula() - Geçersiz stok reddedildi")

        # Geçerli parça
        parca_gecerli = {
            "poz": "P1",
            "cinsi": "IPE200",
            "uzunluk": 1200,
            "adet": 5,
            "kalite": "S235"
        }

        try:
            parca_dogrula(parca_gecerli)
            gec("parca_dogrula() - Geçerli parça kabul edildi")
        except DogrulamaHatasi as e:
            hata("parca_dogrula()", f"Geçerli parça reddedildi: {e}")

        # Geçersiz parça (negatif uzunluk)
        parca_gecersiz = {
            "poz": "P2",
            "cinsi": "IPE200",
            "uzunluk": -1000,
            "adet": 5,
            "kalite": "S235"
        }

        try:
            parca_dogrula(parca_gecersiz)
            hata("parca_dogrula()", "Geçersiz parça kabul edildi")
        except DogrulamaHatasi:
            gec("parca_dogrula() - Geçersiz parça reddedildi")

    except ImportError as e:
        atla("Doğrulama testleri", str(e))
    except Exception as e:
        hata("Doğrulama testleri", f"{type(e).__name__}: {e}")


@test_group("7. UTILS - QR Kod ve Hata Yönetimi")
def test_utils():
    try:
        from backend.utils.qr_generator import qr_kod_olustur

        with tempfile.TemporaryDirectory() as tmpdir:
            qr_path = os.path.join(tmpdir, "test_qr.png")
            qr_kod_olustur("TEST_DATA_12345", qr_path)

            if os.path.isfile(qr_path):
                size = os.path.getsize(qr_path)
                if size > 100:
                    gec(f"qr_kod_olustur() - {size} bytes")
                else:
                    hata("QR kod", "Dosya çok küçük")
            else:
                hata("qr_kod_olustur()", "QR kod oluşturulamadı")

    except ImportError as e:
        atla("QR kod testi", str(e))
    except Exception as e:
        hata("QR kod testi", f"{type(e).__name__}: {e}")

    # Hata yöneticisi
    try:
        from backend.utils.error_handler import GlobalExceptionHandler
        gec("GlobalExceptionHandler import edildi")
    except ImportError as e:
        atla("Hata yöneticisi", str(e))

    # Autosave manager
    try:
        from backend.utils.autosave_manager import AutosaveManager

        with tempfile.TemporaryDirectory() as tmpdir:
            manager = AutosaveManager(tmpdir)
            test_data = {"test": "data"}

            # Recovery kaydet
            path = manager.save_recovery(test_data)
            if manager.has_recovery():
                gec("AutosaveManager - Recovery kaydedildi")
            else:
                hata("AutosaveManager", "Recovery kaydedilemedi")

            # Recovery yükle
            recovered = manager.load_recovery()
            if recovered and recovered.get("test") == "data":
                gec("AutosaveManager - Recovery yüklendi")
            else:
                hata("AutosaveManager", "Recovery yüklenemedi")

            # Recovery temizle
            manager.clear_recovery()
            if not manager.has_recovery():
                gec("AutosaveManager - Recovery temizlendi")
            else:
                hata("AutosaveManager", "Recovery temizlenemedi")

    except ImportError as e:
        atla("Autosave manager", str(e))
    except Exception as e:
        hata("Autosave manager", f"{type(e).__name__}: {e}")


@test_group("8. CONTROLLERS - Stok ve Parça Yönetimi")
def test_controllers():
    try:
        from controllers.stok_controller import StokController
        from controllers.parca_controller import ParcaController

        test_data = {"stok": [], "parcalar": []}

        # Stok controller
        stok_ctrl = StokController(test_data)

        yeni_stok = {
            "cinsi": "IPE200",
            "stok_boyu": 6000,
            "adet": 10,
            "fiyat_m": 50.0
        }

        stok_ctrl.ekle(yeni_stok)
        if len(test_data["stok"]) == 1:
            gec("StokController.ekle() başarılı")
        else:
            hata("StokController.ekle()", "Stok eklenmedi")

        # Parça controller
        parca_ctrl = ParcaController(test_data)

        yeni_parca = {
            "poz": "P1",
            "cinsi": "IPE200",
            "uzunluk": 1200,
            "adet": 5,
            "kalite": "S235"
        }

        parca_ctrl.ekle(yeni_parca)
        if len(test_data["parcalar"]) == 1:
            gec("ParcaController.ekle() başarılı")
        else:
            hata("ParcaController.ekle()", "Parça eklenmedi")

        # Optimizasyon controller
        from controllers.optimizasyon_controller import YedekController

        with tempfile.TemporaryDirectory() as tmpdir:
            from backend.veri import set_aktif_proje
            set_aktif_proje(tmpdir)

            yedek_ctrl = YedekController(test_data)
            yedek_adi = yedek_ctrl.yedek_al("test")

            if yedek_adi:
                gec(f"YedekController.yedek_al() - {yedek_adi}")
            else:
                hata("YedekController.yedek_al()", "Yedek alınamadı")

            yedekler = yedek_ctrl.yedek_listesi()
            if len(yedekler) > 0:
                gec(f"YedekController.yedek_listesi() - {len(yedekler)} yedek")
            else:
                hata("YedekController.yedek_listesi()", "Yedek listesi boş")

    except ImportError as e:
        atla("Controller testleri", str(e))
    except Exception as e:
        hata("Controller testleri", f"{type(e).__name__}: {e}")


@test_group("9. ÇOKLU PROFİL - Kompleks Senaryo")
def test_kompleks_senaryo():
    try:
        from backend.algoritma import optimize_kesim, kesim_raporu_profil
        from backend.config import get_kg_m

        # Gerçekçi çoklu profil senaryosu
        profil_senaryolar = {
            "IPE200": {
                "parcalar": [(1200, 8, "P1"), (600, 5, "P2"), (900, 4, "P3")],
                "stok_boyu": 6000
            },
            "SHS80X80X8": {
                "parcalar": [(800, 10, "S1"), (1500, 6, "S2"), (2000, 3, "S3")],
                "stok_boyu": 6000
            },
            "CHS42.4X2.6": {
                "parcalar": [(500, 12, "C1"), (750, 8, "C2"), (1000, 5, "C3")],
                "stok_boyu": 6000
            }
        }

        toplam_cubuk = 0
        toplam_fire = 0.0
        toplam_kullanim = 0.0

        for profil, senaryo in profil_senaryolar.items():
            try:
                sonuc = optimize_kesim(
                    senaryo["parcalar"],
                    senaryo["stok_boyu"],
                    fire_payi=3
                )

                cubuk_sayisi = len(sonuc)
                toplam_cubuk += cubuk_sayisi

                ortalama_fire = sum(s["fire"] for s in sonuc) / cubuk_sayisi
                toplam_fire += ortalama_fire

                ortalama_verim = sum(s["verimlilik"] for s in sonuc) / cubuk_sayisi
                toplam_kullanim += ortalama_verim

                kg_m = get_kg_m(profil)
                toplam_kg = cubuk_sayisi * senaryo["stok_boyu"] / 1000 * kg_m

                gec(f"{profil}: {cubuk_sayisi} çubuk, verim: {ortalama_verim:.1f}%, {toplam_kg:.1f} kg")

            except Exception as e:
                hata(f"{profil} optimizasyonu", str(e))

        # Genel istatistikler
        ortalama_verim = toplam_kullanim / len(profil_senaryolar)
        gec(f"TOPLAM: {toplam_cubuk} çubuk, ortalama verim: {ortalama_verim:.1f}%")

        if ortalama_verim >= 75:
            gec("Optimizasyon kalitesi: MÜKEMMEL")
        elif ortalama_verim >= 65:
            gec("Optimizasyon kalitesi: İYİ")
        else:
            hata("Optimizasyon kalitesi", f"Düşük verimlilik: {ortalama_verim:.1f}%")

    except Exception as e:
        hata("Kompleks senaryo", f"{type(e).__name__}: {e}")


# ═══════════════════════════════════════════════════════════════════════════
# ANA ÇALIŞTIRICI
# ═══════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print(f"\n{BOLD}{CYN}{'═'*70}{RST}")
    print(f"{BOLD}{CYN}  CutOpt Pro - Kapsamlı Entegrasyon Testi{RST}")
    print(f"{BOLD}{CYN}{'═'*70}{RST}")

    # Tüm testleri çalıştır
    test_config()
    test_algoritma()
    test_veri()
    test_excel()
    test_pdf()
    test_dogrulama()
    test_utils()
    test_controllers()
    test_kompleks_senaryo()

    # Özet
    toplam = _gecen + _hata + _atlanan
    print(f"\n{BOLD}{'═'*70}{RST}")
    print(f"{BOLD}  ÖZET: {toplam} test  —  "
          f"{GRN}{_gecen} geçti{RST}  "
          f"{RED}{_hata} hatalı{RST}  "
          f"{YLW}{_atlanan} atlandı{RST}{BOLD}{RST}")

    if _hata == 0:
        print(f"{BOLD}{GRN}  ✅ TÜM TESTLER BAŞARILI!{RST}")
    else:
        print(f"{BOLD}{RED}  ❌ {_hata} TEST BAŞARISIZ{RST}")

    print(f"{BOLD}{'═'*70}{RST}\n")

    sys.exit(1 if _hata > 0 else 0)
