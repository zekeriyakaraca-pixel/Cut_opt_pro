"""
controllers/stok_controller.py
================================
Stok iş mantığı — UI ile backend arasındaki köprü.
UI sadece bu sınıfı çağırır; backend modüllerini doğrudan import etmez.
"""

from datetime import datetime
from backend.log import log
from backend.veri import sync_stok, save_stok_excel, load_stok_excel_from, yedek_al
from backend.dogrula import stok_dogrula
from backend.config import STOK_EXCEL_FILE
import copy
import os


class StokController:
    def __init__(self, app_data: dict):
        """app_data: uygulama geneli paylaşılan veri sözlüğü (app.data)."""
        self._data = app_data

    # ─────────────────────────────────────────────
    #  OKUMA
    # ─────────────────────────────────────────────
    def stok_listesi_al(self,
                        profil_filtre: str = "Tümü",
                        kalite_filtre: str = "Tümü",
                        arama: str = "",
                        siralama: str = "cinsi",
                        siralama_yon: str = "asc") -> list[tuple[int, dict]]:
        """
        Filtrelenmiş ve sıralanmış (gerçek_index, stok_kayit) çiftlerini döner.

        Args:
            profil_filtre: Profil cinsi filtresi
            kalite_filtre: Kalite filtresi
            arama: Arama metni (profil, boy, kalite içinde arar)
            siralama: Sıralama alanı ("cinsi" | "stok_boyu" | "adet")
            siralama_yon: Sıralama yönü ("asc" | "desc")
        """
        stok = self._data.get("stok", [])

        # Filtreleme
        filtered = [
            (i, s) for i, s in enumerate(stok)
            if (profil_filtre == "Tümü" or s.get("cinsi") == profil_filtre)
            and (kalite_filtre == "Tümü" or s.get("kalite", "S235JR") == kalite_filtre)
        ]

        # Arama
        if arama:
            arama_lower = arama.lower()
            filtered = [
                (i, s) for i, s in filtered
                if (arama_lower in str(s.get("cinsi", "")).lower() or
                    arama_lower in str(s.get("stok_boyu", "")).lower() or
                    arama_lower in str(s.get("kalite", "")).lower() or
                    arama_lower in str(s.get("notlar", "")).lower())
            ]

        # Sıralama
        reverse = (siralama_yon == "desc")

        if siralama == "cinsi":
            filtered.sort(key=lambda x: str(x[1].get("cinsi", "")).lower(), reverse=reverse)
        elif siralama == "stok_boyu":
            filtered.sort(key=lambda x: int(x[1].get("stok_boyu", 0)), reverse=reverse)
        elif siralama == "adet":
            filtered.sort(key=lambda x: int(x[1].get("adet", 0)), reverse=reverse)

        return filtered

    def profil_listesi(self) -> list[str]:
        return sorted(set(s.get("cinsi", "") for s in self._data.get("stok", []) if s.get("cinsi")))

    def kalite_listesi(self) -> list[str]:
        return sorted(set(s.get("kalite", "S235JR") for s in self._data.get("stok", [])))

    def excel_dosyasi_var_mi(self) -> bool:
        return os.path.exists(STOK_EXCEL_FILE)

    def excel_dosyasi_yolu(self) -> str:
        return STOK_EXCEL_FILE

    # ─────────────────────────────────────────────
    #  YAZMA
    # ─────────────────────────────────────────────
    def stok_ekle(self, kayit: dict, undo_stack=None) -> list[str]:
        """
        Stok kaydı ekler.
        Döner: [] başarı, [hata_mesajı, ...] başarısızlık.
        Sadece ⚠ uyarı içeriyorsa listeyi döner — UI ikinci çağrıda zorla kaydedebilir.

        Args:
            kayit:      Stok verisi dict'i
            undo_stack: QUndoStack — verilirse işlem geri alınabilir olur (B1)
        """
        hatalar = stok_dogrula(kayit)
        if hatalar and any(not h.startswith("⚠") for h in hatalar):
            return hatalar  # gerçek hata — kaydetme

        try:
            fiyat_m = float(str(kayit.get("fiyat_m", 0)).replace(",", "."))
        except (ValueError, TypeError):
            fiyat_m = 0.0

        yeni = {
            "cinsi":     str(kayit.get("cinsi", "")),
            "stok_boyu": int(float(kayit.get("stok_boyu", 6000))),
            "adet":      int(float(kayit.get("adet", 1))),
            "kalite":    str(kayit.get("kalite", "S235JR")).strip() or "S235JR",
            "fiyat_m":   fiyat_m,
            "tarih":     datetime.now().strftime("%d.%m.%Y"),
            "notlar":    str(kayit.get("notlar", "")),
        }

        if undo_stack is not None:
            from frontend.commands import StokEkleCommand
            from frontend.state.signals import get_signals
            undo_stack.push(StokEkleCommand(self._data, yeni, get_signals()))
        else:
            self._data["stok"].append(yeni)
            try:
                sync_stok(self._data)
            except Exception:
                self._data["stok"].pop()   # rollback
                raise

        log.info(f"Stok eklendi: {yeni['cinsi']} {yeni['stok_boyu']}mm x{yeni['adet']}")
        return hatalar  # yalnızca ⚠ uyarı varsa döner, [] ise tamam

    def stok_guncelle(self, idx: int, alan: str, deger,
                      undo_stack=None) -> str | None:
        """
        Belirtilen index ve alandaki değeri günceller.
        Döner: None başarı, hata mesajı string başarısızlık.

        Args:
            undo_stack: QUndoStack — verilirse işlem geri alınabilir olur (B1)
        """
        import copy
        stok = self._data.get("stok", [])
        if idx < 0 or idx >= len(stok):
            return f"Geçersiz index: {idx}"
        kayit = stok[idx]
        try:
            if alan == "stok_boyu":
                yeni = int(float(deger))
                if yeni <= 0: return "Stok boyu sıfır/negatif olamaz."
            elif alan == "adet":
                yeni = int(float(deger))
                if yeni < 0: return "Adet negatif olamaz."
            elif alan == "fiyat_m":
                yeni = float(str(deger).replace(",", ".")) if deger else 0.0
                if yeni < 0: return "Fiyat negatif olamaz."
            else:
                yeni = str(deger)
        except (ValueError, TypeError) as e:
            return f"{alan} geçersiz değer: {e}"

        if undo_stack is not None:
            from frontend.commands import StokGuncelleCommand
            from frontend.state.signals import get_signals
            eski = copy.deepcopy(kayit.get(alan))
            undo_stack.push(StokGuncelleCommand(
                self._data, idx, alan, eski, yeni, get_signals()
            ))
        else:
            eski_deger = copy.deepcopy(kayit.get(alan))
            kayit[alan] = yeni
            try:
                sync_stok(self._data)
            except Exception:
                kayit[alan] = eski_deger   # rollback
                raise
        return None

    def stok_sil(self, idx_listesi: list[int], undo_stack=None) -> int:
        """Verilen indexlerdeki kayıtları siler. Silinen kayıt sayısını döner.

        Args:
            undo_stack: QUndoStack — verilirse işlem geri alınabilir olur (B1)
        """
        if undo_stack is not None:
            from frontend.commands import StokSilCommand
            from frontend.state.signals import get_signals
            undo_stack.push(StokSilCommand(self._data, idx_listesi, get_signals()))
            log.info(f"Stok silindi (undo'lu): {len(idx_listesi)} kayıt")
            return len(idx_listesi)

        stok = self._data.get("stok", [])
        snapshot = copy.deepcopy(stok)
        for idx in sorted(set(idx_listesi), reverse=True):
            if 0 <= idx < len(stok):
                del stok[idx]
        try:
            sync_stok(self._data)
        except Exception:
            self._data["stok"][:] = snapshot   # rollback (in-place)
            raise
        log.info(f"Stok silindi: {len(idx_listesi)} kayıt")
        return len(idx_listesi)

    def stok_temizle(self) -> None:
        """Tüm stoğu temizler, öncesinde yedek alır."""
        yedek_al("temizle_oncesi")
        self._data["stok"] = []
        sync_stok(self._data)
        log.info("Stok tamamen temizlendi")

    # ─────────────────────────────────────────────
    #  EXCEL
    # ─────────────────────────────────────────────
    def excel_export(self) -> str:
        """Excel'e aktarır. Döner: kaydedilen dosya yolu."""
        save_stok_excel(self._data["stok"])
        log.info(f"Stok Excel'e aktarıldı: {STOK_EXCEL_FILE}")
        return STOK_EXCEL_FILE

    def excel_yukle(self, dosya: str, mod: str = "ekle", max_total: int = -1) -> tuple[int, list[str]]:
        """
        Excel'den stok yükler.
        mod: 'ekle' → üstüne ekle, 'degistir' → temizleyip yükle
        Döner: (eklenen_kayıt_sayısı, hata_listesi)
        hata_listesi[0] 'limit' ile başlıyorsa bu bir lisans uyarısıdır.
        """
        try:
            yeni = load_stok_excel_from(dosya)
            if not yeni:
                return 0, ["Dosyada stok verisi bulunamadı."]
            
            mevcut_sayi = 0 if mod == "degistir" else len(self._data.get("stok", []))
            eklenecek = yeni
            atlanan = 0

            if max_total > 0:
                kalan_kontenjan = max_total - mevcut_sayi
                if kalan_kontenjan <= 0:
                    return 0, [f"limit:Lisans sınırınız ({max_total}) nedeniyle yeni kayıt eklenemedi."]
                
                if len(yeni) > kalan_kontenjan:
                    atlanan = len(yeni) - kalan_kontenjan
                    eklenecek = yeni[:kalan_kontenjan]

            if mod == "degistir":
                self._data["stok"] = eklenecek
            else:
                self._data["stok"].extend(eklenecek)

            sync_stok(self._data)
            
            # --- Profil Doğrulama Uyarılarını Topla ---
            unique_warnings = set()
            for r in eklenecek:
                row_errors = stok_dogrula(r)
                for h in row_errors:
                    if h.startswith("⚠"):
                        unique_warnings.add(h)

            msg_list = list(unique_warnings)
            if atlanan > 0:
                msg_list.insert(0, f"limit:Lisans sınırınız ({max_total}) nedeniyle {atlanan} kayıt atlandı.")
            
            log.info(f"Stok Excel'den yüklendi: {len(eklenecek)} kayıt ({mod}), {atlanan} atlandı")
            return len(eklenecek), msg_list
        except Exception as e:
            log.error(f"excel_yukle hatası: {e}")
            return 0, [str(e)]
