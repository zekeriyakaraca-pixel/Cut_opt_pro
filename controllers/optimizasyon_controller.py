"""
controllers/optimizasyon_controller.py
========================================
Optimizasyon, rapor ve Excel iş mantığı.
"""

import os
from collections import defaultdict
from datetime import datetime

from backend.log import log
from backend.veri import save_data, sync_stok
from backend.algoritma import optimize_kesim, rapor_olustur, operator_karti_olustur, kesim_raporu_profil
from backend.excel_io import excel_export
from backend.dogrula import uyumsuzluk_kontrol
from backend.pdf_export import (
    pdf_kesim_karti_olustur,
    pdf_malzeme_listesi_olustur,
    pdf_gorsel_kesim_plani
)


class OptimizasyonController:
    def __init__(self, app_data: dict):
        self._data  = app_data
        self._hafiza: dict = {}   # {profil: {sonuc, stok_boyu, fire_payi, min_fire}}
        self._son_sonuclar: dict = {}
        self._son_fire     = 3
        self._son_min_fire = 0
        self._son_strateji = "buyuk_once"
        self._stok_guncellendi = False

    # ─────────────────────────────────────────────
    #  SORGULAR
    # ─────────────────────────────────────────────
    def hafiza_bos_mu(self) -> bool:
        return not bool(self._hafiza)

    def hafiza_profilleri(self) -> list[str]:
        return list(self._hafiza.keys())

    def hafiza_cubuk_sayisi(self) -> int:
        return sum(len(v.get("sonuc", [])) for v in self._hafiza.values())

    def son_sonuclar(self) -> dict:
        # app.data ile senkronize et
        if self._son_sonuclar:
            self._data["son_sonuclar"] = self._son_sonuclar
        # app.data'dan da kontrol et
        elif "son_sonuclar" in self._data and self._data["son_sonuclar"]:
            self._son_sonuclar = self._data["son_sonuclar"]
        return self._son_sonuclar

    def stok_boylari_dict(self) -> dict:
        return {p: v.get("stok_boyu", 6000) for p, v in self._hafiza.items()}

    def uyumsuzluk_kontrol(self, profiller: list[str]) -> dict:
        ilgili = [p for p in self._data.get("parcalar", [])
                  if p.get("cinsi") in profiller]
        return uyumsuzluk_kontrol(ilgili, self._data.get("stok", []))

    # ─────────────────────────────────────────────
    #  OPTİMİZASYON
    # ─────────────────────────────────────────────
    def stok_ozeti(self, profil: str, kalite: str = None,
                   strateji: str = "buyuk_once") -> list[tuple[int, int]]:
        """(stok_boyu, adet) çiftlerini stratejiye göre sıralı döner."""
        stok_girisleri = [
            s for s in self._data.get("stok", [])
            if s.get("cinsi") == profil and s.get("adet", 0) > 0
            and (kalite is None or s.get("kalite", "S235JR") == kalite)
        ]
        if strateji == "eski_once":
            def _tarih_key(s):
                try:
                    d, m, y = s.get("tarih", "01.01.2099").split(".")
                    return (int(y), int(m), int(d))
                except Exception:
                    return (2099, 12, 31)
            min_tarih = {}
            boylar    = defaultdict(int)
            for s in stok_girisleri:
                sb = s["stok_boyu"]
                boylar[sb] += s["adet"]
                tk = _tarih_key(s)
                if sb not in min_tarih or tk < min_tarih[sb]:
                    min_tarih[sb] = tk
            return sorted(boylar.items(), key=lambda x: min_tarih.get(x[0], (2099,12,31)))
        boylar = defaultdict(int)
        for s in stok_girisleri:
            boylar[s["stok_boyu"]] += s["adet"]
        return sorted(boylar.items(), reverse=(strateji == "buyuk_once"))

    def ffd_stok(self, parcalar_flat: list, stok_boy: int,
                 stok_adet: int, fire_payi: int) -> tuple[list, list]:
        """FFD ile stok çubuklarına yerleştir. (sonuc_cubuklar, kalan_parcalar)"""
        cubuklar = []
        kalan    = []
        for item in parcalar_flat:
            uzunluk = item[0]
            if uzunluk > stok_boy:
                kalan.append(item)
                continue
            yerlestirildi = False
            for i, (bos, kesimler) in enumerate(cubuklar):
                if bos >= uzunluk + fire_payi:
                    cubuklar[i] = (bos - uzunluk - fire_payi, kesimler + [item])
                    yerlestirildi = True
                    break
            if not yerlestirildi:
                if len(cubuklar) < stok_adet:
                    cubuklar.append((stok_boy - uzunluk - fire_payi, [item]))
                else:
                    kalan.append(item)
        sonuc = [
            {"cubuk_no":   i + 1,
             "kesimler":   ks,
             "kullanilan": stok_boy - bos,
             "fire":       bos,
             "verimlilik": round((stok_boy - bos) / stok_boy * 100, 1),
             "stok_boyu":  stok_boy,
             "kaynak":     "stok",
             "fiyat_m":    0.0}
            for i, (bos, ks) in enumerate(cubuklar)
        ]
        return sonuc, kalan

    @staticmethod
    def parca_listesi_duzenle(parcalar_flat: list) -> list:
        sayac = defaultdict(int)
        for item in parcalar_flat:
            sayac[item] += 1
        return [(key[0], count, key[1], *key[2:]) for key, count in sayac.items()]

    def optimize(self, secimler: dict, fire_payi: int,
                 min_fire: int, strateji: str) -> tuple[dict, str | None]:
        """
        Optimizasyonu çalıştırır.
        Döner: (yeni_sonuclar_dict, hata_mesaji_veya_None)
        """
        plan      = secimler  # {profil: {kalite: {stok_list, std_boy, fiyat_m}}}
        yeni      = {}

        for profil, kal_secimler in plan.items():
            sonuc_cubuklar = []
            for kalite, secim in kal_secimler.items():
                plist     = [(p["uzunluk"], p["adet"], p["poz"], p.get("aciklama", "")) 
                             for p in self._data.get("parcalar", [])
                             if p.get("cinsi") == profil
                             and p.get("kalite", "S235JR") == kalite]
                stok_list = secim.get("stok_list", [])
                std_boy   = secim.get("std_boy")
                fiyat_m   = secim.get("fiyat_m", 0.0)

                parcalar_flat = sorted(
                    [(u, pz, ac) if ac else (u, pz) for u, a, pz, ac in plist for _ in range(a)],
                    key=lambda x: -x[0])
                kalan = parcalar_flat

                for stok_boy, stok_adet in stok_list:
                    if not kalan: break
                    res, kalan = self.ffd_stok(kalan, stok_boy, stok_adet, fire_payi)
                    for s in res:
                        s["cubuk_no"] = len(sonuc_cubuklar) + s["cubuk_no"]
                        s["kalite"]   = kalite
                    sonuc_cubuklar.extend(res)

                if kalan:
                    if std_boy is None:
                        return {}, f"[{profil}/{kalite}] Stok yetmedi, standart boy seçilmedi."
                    try:
                        std_sonuc = optimize_kesim(
                            self.parca_listesi_duzenle(kalan), std_boy, fire_payi)
                        for s in std_sonuc:
                            s["stok_boyu"] = std_boy
                            s["kalite"]    = kalite
                            s["cubuk_no"]  = len(sonuc_cubuklar) + s["cubuk_no"]
                            s["kaynak"]    = "std"
                            s["fiyat_m"]   = fiyat_m
                        sonuc_cubuklar.extend(std_sonuc)
                    except ValueError as e:
                        log.error(f"optimize_kesim [{profil}/{kalite}]: {e}")
                        return {}, str(e)

            if sonuc_cubuklar:
                yeni[profil] = sonuc_cubuklar

        if not yeni:
            return {}, "Hiçbir profil optimize edilemedi."

        # Hafızaya kaydet
        for profil, sonuc in yeni.items():
            sb = sonuc[0].get("stok_boyu", 6000) if sonuc else 6000
            self._hafiza[profil] = {
                "sonuc": sonuc, "stok_boyu": sb,
                "fire_payi": fire_payi, "min_fire": min_fire
            }
        self._son_sonuclar     = yeni
        self._data["son_sonuclar"] = yeni  # app.data'ya kaydet
        self._son_fire         = fire_payi
        self._son_min_fire     = min_fire
        self._son_strateji     = strateji
        self._stok_guncellendi = False
        log.info(f"Optimizasyon: {len(yeni)} profil, "
                 f"{sum(len(v) for v in yeni.values())} çubuk")
        return yeni, None

    def hafizayi_temizle(self) -> None:
        self._hafiza.clear()
        self._son_sonuclar = {}
        log.info("Hafıza temizlendi")

    # ─────────────────────────────────────────────
    #  RAPORLAR
    # ─────────────────────────────────────────────
    def maliyet_hesapla(self, sonuclar: dict) -> float:
        toplam = 0.0
        for sonuc in sonuclar.values():
            for s in sonuc:
                if s.get("kaynak") == "std" and s.get("fiyat_m", 0) > 0:
                    toplam += s["stok_boyu"] / 1000 * s["fiyat_m"]
        return round(toplam, 2)

    def rapor_olustur(self, sonuclar: dict = None) -> tuple[str, str]:
        son = sonuclar or {p: v["sonuc"] for p, v in self._hafiza.items()}
        return rapor_olustur(
            son, self.stok_boylari_dict(), self._son_fire,
            self._data.get("parcalar", []),
            self._data.get("proje", {}),
            min_fire=self._son_min_fire,
            stok_data=self._data.get("stok", []))

    def operator_karti_olustur(self) -> str:
        return operator_karti_olustur(
            self._son_sonuclar, self.stok_boylari_dict(),
            self._son_fire, self._data.get("parcalar", []),
            self._data.get("proje", {}), min_fire=self._son_min_fire)

    # ─────────────────────────────────────────────
    #  KAYDETME
    # ─────────────────────────────────────────────
    def txt_kaydet(self, tur: str, klasor: str) -> list[str]:
        """
        tur: 'kesim' | 'malzeme' | 'operator'
        Döner: kaydedilen dosya yollarının listesi.
        """
        proje      = self._data.get("proje", {})
        proje_ismi = proje.get("proje_ismi", "Proje 1") or "Proje 1"
        guvenli    = "".join(c for c in proje_ismi if c not in r'\/:*?"<>|').strip() or "Proje 1"
        tarih      = datetime.now().strftime("%Y%m%d_%H%M")
        os.makedirs(klasor, exist_ok=True)
        kaydedilenler = []

        if tur == "kesim":
            for profil, sonuc in self._son_sonuclar.items():
                plist = [p for p in self._data.get("parcalar", [])
                         if p.get("cinsi") == profil]
                kt = kesim_raporu_profil(
                    profil, sonuc, plist,
                    self._data.get("stok", []),
                    self._son_fire, proje,
                    min_fire=self._son_min_fire)
                gp    = "".join(c for c in profil if c not in r'\/:*?"<>|').strip()
                dosya = os.path.join(klasor, f"{gp}_{tarih}.txt")
                with open(dosya, "w", encoding="utf-8") as f:
                    f.write(kt)
                kaydedilenler.append(dosya)

        elif tur == "malzeme":
            _, mal = self.rapor_olustur()
            dosya = os.path.join(klasor, f"{guvenli}_malzeme_{tarih}.txt")
            with open(dosya, "w", encoding="utf-8") as f:
                f.write(mal)
            kaydedilenler.append(dosya)

        elif tur == "operator":
            icerik = self.operator_karti_olustur()
            dosya  = os.path.join(klasor, f"{guvenli}_operator_karti_{tarih}.txt")
            with open(dosya, "w", encoding="utf-8") as f:
                f.write(icerik)
            kaydedilenler.append(dosya)

        log.info(f"txt_kaydet [{tur}]: {len(kaydedilenler)} dosya → {klasor}")
        return kaydedilenler

    def excel_export(self, klasor: str) -> str:
        """Excel raporu oluşturur. Döner: dosya yolu."""
        proje      = self._data.get("proje", {})
        proje_ismi = proje.get("proje_ismi", "Proje 1") or "Proje 1"
        guvenli    = "".join(c for c in proje_ismi if c not in r'\/:*?"<>|').strip() or "Proje 1"
        tarih      = datetime.now().strftime("%Y%m%d_%H%M")
        os.makedirs(klasor, exist_ok=True)
        dosya      = os.path.join(klasor, f"{guvenli}_rapor_{tarih}.xlsx")
        birlesik   = {p: v["sonuc"] for p, v in self._hafiza.items()}
        excel_export(birlesik, self.stok_boylari_dict(), self._son_fire,
                     self._data.get("parcalar", []), dosya, proje,
                     stok_data=self._data.get("stok", []))
        log.info(f"Excel raporu: {dosya}")
        return dosya

    # ─────────────────────────────────────────────
    #  PDF EXPORT (v2.4)
    # ─────────────────────────────────────────────
    def pdf_kesim_karti_kaydet(self, klasor: str) -> tuple[bool, str]:
        """
        Operatör kesim kartı PDF'i oluşturur.
        Döner: (basarili, dosya_yolu)
        """
        if not self._son_sonuclar:
            return False, "Optimizasyon sonucu yok."

        proje      = self._data.get("proje", {})
        proje_ismi = proje.get("proje_ismi", "Proje 1") or "Proje 1"
        guvenli    = "".join(c for c in proje_ismi if c not in r'\/:*?"<>|').strip() or "Proje 1"
        tarih      = datetime.now().strftime("%Y%m%d_%H%M")
        os.makedirs(klasor, exist_ok=True)
        dosya = os.path.join(klasor, f"{guvenli}_kesim_karti_{tarih}.pdf")

        basarili = pdf_kesim_karti_olustur(
            self._son_sonuclar,
            self.stok_boylari_dict(),
            self._son_fire,
            self._data.get("parcalar", []),
            proje,
            dosya,
            min_fire=self._son_min_fire
        )

        if basarili:
            log.info(f"PDF kesim kartı: {dosya}")
            return True, dosya
        else:
            return False, "PDF oluşturulamadı."

    def pdf_malzeme_listesi_kaydet(self, klasor: str) -> tuple[bool, str]:
        """
        Malzeme listesi PDF'i oluşturur.
        Döner: (basarili, dosya_yolu)
        """
        if not self._son_sonuclar:
            return False, "Optimizasyon sonucu yok."

        proje      = self._data.get("proje", {})
        proje_ismi = proje.get("proje_ismi", "Proje 1") or "Proje 1"
        guvenli    = "".join(c for c in proje_ismi if c not in r'\/:*?"<>|').strip() or "Proje 1"
        tarih      = datetime.now().strftime("%Y%m%d_%H%M")
        os.makedirs(klasor, exist_ok=True)
        dosya = os.path.join(klasor, f"{guvenli}_malzeme_listesi_{tarih}.pdf")

        basarili = pdf_malzeme_listesi_olustur(
            self._son_sonuclar,
            self.stok_boylari_dict(),
            self._data.get("parcalar", []),
            self._data.get("stok", []),
            proje,
            dosya
        )

        if basarili:
            log.info(f"PDF malzeme listesi: {dosya}")
            return True, dosya
        else:
            return False, "PDF oluşturulamadı."

    def pdf_gorsel_plan_kaydet(self, klasor: str, profil: str = None) -> tuple[bool, list[str]]:
        """
        Görsel kesim planı PDF'leri oluşturur.
        profil=None ise tüm profiller için ayrı PDF.
        Döner: (basarili, [dosya_yollari])
        """
        if not self._son_sonuclar:
            return False, []

        proje      = self._data.get("proje", {})
        proje_ismi = proje.get("proje_ismi", "Proje 1") or "Proje 1"
        guvenli    = "".join(c for c in proje_ismi if c not in r'\/:*?"<>|').strip() or "Proje 1"
        tarih      = datetime.now().strftime("%Y%m%d_%H%M")
        os.makedirs(klasor, exist_ok=True)

        dosyalar = []
        profiller = [profil] if profil else list(self._son_sonuclar.keys())

        for prof in profiller:
            if prof not in self._son_sonuclar:
                continue

            prof_guvenli = "".join(c for c in prof if c not in r'\/:*?"<>|').strip()
            dosya = os.path.join(klasor, f"{guvenli}_gorsel_{prof_guvenli}_{tarih}.pdf")

            basarili = pdf_gorsel_kesim_plani(
                prof,
                self._son_sonuclar[prof],
                self.stok_boylari_dict().get(prof, 6000),
                proje,
                dosya
            )

            if basarili:
                dosyalar.append(dosya)
                log.info(f"PDF görsel plan: {dosya}")

        return len(dosyalar) > 0, dosyalar

    # ─────────────────────────────────────────────
    #  STOK GÜNCELLEME
    # ─────────────────────────────────────────────
    def stok_guncelle_kayit_sonrasi(self) -> tuple[bool, str]:
        """
        Kullanılan çubukları stoktan düşer.
        Döner: (degisiklik_var_mi, bilgi_mesaji)
        """
        if self._stok_guncellendi or not self._hafiza:
            return False, ""
        proje_ismi = self._data.get("proje", {}).get("proje_ismi", "Proje 1") or "Proje 1"
        not_metni  = f"{proje_ismi} projesinde kullanıldı."
        stok       = self._data.get("stok", [])
        degisiklik = False
        sifir      = []

        for profil, hv in self._hafiza.items():
            kullanilan = len(hv.get("sonuc", []))
            sb         = hv.get("stok_boyu", 6000)
            uygun      = [(i, s) for i, s in enumerate(stok)
                          if s.get("cinsi") == profil and s.get("stok_boyu") == sb]
            kalan = kullanilan
            for idx, kayit in uygun:
                if kalan <= 0: break
                mevcut = kayit.get("adet", 0)
                dusulen = min(mevcut, kalan)
                stok[idx]["adet"] = mevcut - dusulen
                kalan -= dusulen
                mn = stok[idx].get("notlar", "")
                if not_metni not in mn:
                    stok[idx]["notlar"] = (mn + ("  |  " if mn else "") + not_metni).strip()
                degisiklik = True
                if stok[idx]["adet"] <= 0:
                    sifir.append(stok[idx].get("cinsi", "?"))

        if degisiklik:
            sync_stok(self._data)
            self._stok_guncellendi = True
            mesaj = f"Stok güncellendi. Not: '{not_metni}'"
            if sifir:
                mesaj += "\n\n⚠  Stok adedi 0'a düşen profiller:\n" + \
                         "\n".join(f"  • {p}" for p in set(sifir))
            return True, mesaj
        return False, ""


# ─────────────────────────────────────────────
#  YEDEK CONTROLLER
# ─────────────────────────────────────────────
class YedekController:
    def __init__(self, app_data: dict, frames: dict = None):
        """frames: {'stok': StokPage, 'parcalar': ParcaPage, ...}"""
        self._data   = app_data
        self._frames = frames or {}

    def yedek_al(self, etiket: str = "manuel") -> str | None:
        # _aktif_proje_dir module-level'da ayarlı olduğu için doğrudan çağır
        from backend.veri import yedek_al as _yedek_al
        return _yedek_al(etiket)

    def yedek_listesi(self) -> list[dict]:
        from backend.veri import yedekleri_listele
        return yedekleri_listele()

    def geri_yukle(self, klasor_yolu: str) -> tuple[bool, str]:
        """
        Yedeği geri yükler.
        Döner: (basarili, mesaj)
        """
        from backend.veri import yedek_al as _yedek_al, yedekten_yukle
        from backend.veri import sync_stok
        try:
            _yedek_al("geri_yukleme_oncesi")
            yeni_veri = yedekten_yukle(klasor_yolu)
            self._data.update(yeni_veri)
            sync_stok(self._data)
            # Tüm sayfaları yenile
            for frame in self._frames.values():
                if hasattr(frame, "refresh"):
                    frame.refresh()
            log.info(f"Yedek geri yüklendi: {klasor_yolu}")
            return True, "Yedek başarıyla geri yüklendi."
        except Exception as e:
            log.error(f"Yedek geri yükleme hatası: {e}")
            return False, str(e)
