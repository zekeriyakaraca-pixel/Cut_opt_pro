"""
controllers/parca_controller.py
=================================
Parça listesi iş mantığı.
"""

from backend.log import log
from backend.veri import save_data, yedek_al
from backend.excel_io import parse_xlsx
from backend.dogrula import parca_dogrula


class ParcaController:
    def __init__(self, app_data: dict):
        self._data = app_data

    # ─────────────────────────────────────────────
    #  OKUMA
    # ─────────────────────────────────────────────
    def parca_listesi_al(self,
                         profil_filtre: str = "Tümü",
                         arama: str = "",
                         siralama: str = "poz",
                         siralama_yon: str = "asc") -> list[tuple[int, dict]]:
        """
        Filtrelenmiş ve sıralanmış (gerçek_index, parca) çiftlerini döner.

        Args:
            profil_filtre: Profil cinsi filtresi
            arama: Arama metni (poz, profil, kalite içinde arar)
            siralama: Sıralama alanı ("poz" | "cinsi" | "uzunluk" | "adet")
            siralama_yon: Sıralama yönü ("asc" | "desc")
        """
        parcalar = self._data.get("parcalar", [])

        # Filtreleme
        filtered = [
            (i, p) for i, p in enumerate(parcalar)
            if profil_filtre == "Tümü" or p.get("cinsi") == profil_filtre
        ]

        # Arama
        if arama:
            arama_lower = arama.lower()
            filtered = [
                (i, p) for i, p in filtered
                if (arama_lower in str(p.get("poz", "")).lower() or
                    arama_lower in str(p.get("cinsi", "")).lower() or
                    arama_lower in str(p.get("kalite", "")).lower() or
                    arama_lower in str(p.get("uzunluk", "")).lower())
            ]

        # Sıralama
        reverse = (siralama_yon == "desc")

        if siralama == "poz":
            filtered.sort(key=lambda x: str(x[1].get("poz", "")).lower(), reverse=reverse)
        elif siralama == "cinsi":
            filtered.sort(key=lambda x: str(x[1].get("cinsi", "")).lower(), reverse=reverse)
        elif siralama == "uzunluk":
            filtered.sort(key=lambda x: int(x[1].get("uzunluk", 0)), reverse=reverse)
        elif siralama == "adet":
            filtered.sort(key=lambda x: int(x[1].get("adet", 0)), reverse=reverse)

        return filtered

    def profil_listesi(self) -> list[str]:
        return sorted(set(p.get("cinsi", "") for p in self._data.get("parcalar", []) if p.get("cinsi")))

    def stok_boylari(self, cinsi: str) -> list[int]:
        """Belirli profil için stokta bulunan boyları döner."""
        return [s["stok_boyu"] for s in self._data.get("stok", [])
                if s.get("cinsi") == cinsi]

    # ─────────────────────────────────────────────
    #  YAZMA
    # ─────────────────────────────────────────────
    def parca_ekle(self, kayit: dict, undo_stack=None) -> list[str]:
        """
        Parça ekler.
        Döner: [] başarı, [hata, ...] başarısızlık.

        Args:
            undo_stack: QUndoStack — verilirse işlem geri alınabilir olur (B1)
        """
        mevcut    = self._data.get("parcalar", [])
        stok_b    = self.stok_boylari(kayit.get("cinsi", ""))
        hatalar   = parca_dogrula(kayit, mevcut, stok_b)

        if hatalar and any(not h.startswith("⚠") for h in hatalar):
            return hatalar

        try:
            yeni = {
                "poz":     str(kayit.get("poz", "")).strip(),
                "cinsi":   str(kayit.get("cinsi", "")),
                "uzunluk": int(float(kayit.get("uzunluk", 0))),
                "adet":    int(float(kayit.get("adet", 1))),
                "kalite":  str(kayit.get("kalite", "S235JR")).strip() or "S235JR",
                "aciklama": str(kayit.get("aciklama", "")).strip(),
            }
        except (ValueError, TypeError) as e:
            return [f"Kayıt hatası: {e}"]

        if undo_stack is not None:
            from frontend.commands import ParcaEkleCommand
            from frontend.state.signals import get_signals
            undo_stack.push(ParcaEkleCommand(self._data, yeni, get_signals()))
        else:
            self._data["parcalar"].append(yeni)
            save_data(self._data)

        log.info(f"Parça eklendi: {yeni['cinsi']} {yeni['uzunluk']}mm poz={yeni['poz']}")
        return hatalar  # uyarılar varsa döner, [] ise tamam

    def parca_guncelle(self, idx: int, alan: str, deger,
                       uyari_callback=None, undo_stack=None) -> str | None:
        """
        Parça günceller.
        Döner: None başarı, hata mesajı başarısızlık.

        Args:
            uyari_callback(mesaj): stok boyunu aşma uyarısı için
            undo_stack: QUndoStack — verilirse işlem geri alınabilir olur (B1)
        """
        import copy
        parcalar = self._data.get("parcalar", [])
        if idx < 0 or idx >= len(parcalar):
            return f"Geçersiz index: {idx}"
        kayit  = parcalar[idx]
        stok_b = self.stok_boylari(kayit.get("cinsi", ""))
        try:
            if alan == "uzunluk":
                yeni = int(float(deger))
                if yeni <= 0: return "Uzunluk sıfır/negatif olamaz."
                if stok_b and yeni > max(stok_b) and uyari_callback:
                    uyari_callback(f"{yeni}mm stok boyundan büyük. Yine de kaydedildi.")
            elif alan == "adet":
                yeni = int(float(deger))
                if yeni <= 0: return "Adet sıfır/negatif olamaz."
            else:
                yeni = str(deger)
        except (ValueError, TypeError) as e:
            return f"{alan} geçersiz değer: {e}"

        if undo_stack is not None:
            from frontend.commands import ParcaGuncelleCommand
            from frontend.state.signals import get_signals
            eski = copy.deepcopy(kayit.get(alan))
            undo_stack.push(ParcaGuncelleCommand(
                self._data, idx, alan, eski, yeni, get_signals()
            ))
        else:
            kayit[alan] = yeni
            save_data(self._data)
        return None

    def parca_sil(self, idx_listesi: list[int], undo_stack=None) -> int:
        """Verilen indexlerdeki parçaları siler. Silinen kayıt sayısını döner.

        Args:
            undo_stack: QUndoStack — verilirse işlem geri alınabilir olur (B1)
        """
        if undo_stack is not None:
            from frontend.commands import ParcaSilCommand
            from frontend.state.signals import get_signals
            undo_stack.push(ParcaSilCommand(self._data, idx_listesi, get_signals()))
            log.info(f"Parça silindi (undo'lu): {len(idx_listesi)} kayıt")
            return len(idx_listesi)

        parcalar = self._data.get("parcalar", [])
        for idx in sorted(set(idx_listesi), reverse=True):
            if 0 <= idx < len(parcalar):
                del parcalar[idx]
        save_data(self._data)
        log.info(f"Parça silindi: {len(idx_listesi)} kayıt")
        return len(idx_listesi)

    def parca_temizle(self) -> None:
        yedek_al("temizle_oncesi")
        self._data["parcalar"] = []
        save_data(self._data)
        log.info("Parça listesi tamamen temizlendi")

    def nc1_yukle(self, dosyalar: list[str], max_total: int = -1) -> tuple[int, int, list[str]]:
        """
        NC1 dosyalarını parse edip parça listesine ekler.

        Args:
            dosyalar:  .nc1 dosya yolları listesi
            max_total: Maksimum toplam parça limiti (-1 = sınırsız)

        Returns:
            (eklenen_parca_sayisi, toplam_delik_sayisi, hata_listesi)
        """
        from backend.nc1_parser import parse_nc1_files
        from frontend.state.signals import get_signals

        parcalar_veri, hatalar = parse_nc1_files(dosyalar)
        eklenen = 0
        toplam_delik = 0

        for veri in parcalar_veri:
            # Plaka profilleri atla (PL ile başlayan veya "plate" içeren)
            cinsi_nc1 = str(veri.get("cinsi", "")).upper()
            if cinsi_nc1.startswith("PL") or "PLATE" in cinsi_nc1:
                log.debug(f"NC1: plaka profili atlandı → {veri.get('cinsi')}")
                continue

            mevcut_sayi = len(self._data.get("parcalar", []))
            if max_total > 0 and mevcut_sayi >= max_total:
                hatalar.append(f"limit:Lisans sınırı ({max_total}) doldu, {len(parcalar_veri) - eklenen} parça atlandı.")
                break

            yeni = {
                "poz":         str(veri.get("poz", "")).strip(),
                "cinsi":       str(veri.get("cinsi", "")),
                "uzunluk":     int(veri.get("uzunluk", 0)),
                "adet":        int(veri.get("adet", 1)),
                "kalite":      str(veri.get("kalite", "S235JR")).strip() or "S235JR",
                "aciklama":    str(veri.get("aciklama", "")),
                "delikler":    veri.get("delikler", []),
                "profil_detay": veri.get("profil_detay", {}),
            }
            self._data.setdefault("parcalar", []).append(yeni)
            eklenen += 1
            toplam_delik += len(yeni["delikler"])

        if eklenen > 0:
            save_data(self._data)
            try:
                get_signals().delikler_degisti.emit()
                get_signals().parca_degisti.emit()
            except Exception:
                pass
            log.info(f"NC1 yüklendi: {eklenen} parça, {toplam_delik} delik")

        return eklenen, toplam_delik, hatalar

    def excel_yukle(self, dosya: str, sheet_name: str = None, max_total: int = -1) -> tuple[int, list[str]]:
        """
        Döner: (eklenen_sayı, hata_listesi)
        """
        try:
            yeni = parse_xlsx(dosya, sheet_name=sheet_name)
            if not yeni:
                return 0, ["Profil bulunamadı."]

            mevcut_sayi = len(self._data.get("parcalar", []))
            eklenecek = yeni
            atlanan = 0

            if max_total > 0:
                kalan_kontenjan = max_total - mevcut_sayi
                if kalan_kontenjan <= 0:
                    return 0, [f"limit:Mevcut {mevcut_sayi} parça ile lisans sınırına (max {max_total}) zaten ulaştınız."]
                
                if len(yeni) > kalan_kontenjan:
                    atlanan = len(yeni) - kalan_kontenjan
                    eklenecek = yeni[:kalan_kontenjan]

            self._data["parcalar"].extend(eklenecek)
            save_data(self._data)
            
            # --- Profil Doğrulama Uyarılarını Topla ---
            unique_warnings = set()
            mevcut_parcalar = self._data.get("parcalar", [])[:-len(eklenecek)] # Eklenmeden önceki parcalar
            for r in eklenecek:
                # parca_dogrula(kayit, mevcut_liste, stok_boylari)
                # Buradaki stok_boylari için boş liste gönderiyoruz (Excel import'ta boy uyarısı istenmiyor genelde)
                row_errors = parca_dogrula(r, mevcut_parcalar, [])
                for h in row_errors:
                    if h.startswith("⚠"):
                        unique_warnings.add(h)

            msg_list = list(unique_warnings)
            if atlanan > 0:
                msg_list.insert(0, f"limit:Lisans sınırınız ({max_total}) nedeniyle {atlanan} parça atlandı.")
            
            log.info(f"Parça Excel'den yüklendi: {len(eklenecek)} kayıt, {atlanan} atlandı")
            return len(eklenecek), msg_list
        except Exception as e:
            log.error(f"parca excel_yukle hatası: {e}")
            return 0, [str(e)]
