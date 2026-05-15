"""
frontend/state/app_state.py — Merkezi Uygulama Durumu
=====================================================
AppState; proje bilgileri, data sözlüğü ve oturum verilerini
tek, tip-güvenli bir dataclass'ta toplar.

Qt gerektirmez — saf Python, kolayca test edilebilir.

Kullanım:
    state = AppState()
    state.proje_dir = "/projeler/fabrika"
    state.data["stok"] = [...]

    if state.is_loaded:
        stok = state.get_stok()
"""

from __future__ import annotations

import copy
import threading
from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class AppState:
    """
    Merkezi uygulama durum nesnesi.

    main.py'deki dağınık ``self.data``, ``self.proje_dir`` vb.
    alanlarının tip-güvenli karşılığı.  Mevcut kod yavaş yavaş
    bu sınıfa geçebilir; geçiş tamamlanana kadar ikisi birlikte
    yaşayabilir.
    """

    # ── Proje ────────────────────────────────────────────────────────────
    proje_dir: str = ""
    proje_adi: str = ""

    # ── Ham veri sözlüğü (geriye uyumluluk) ─────────────────────────────
    data: Dict[str, Any] = field(default_factory=dict)

    # ── Optimizasyon oturum verileri ─────────────────────────────────────
    son_sonuclar: Dict[str, Any] = field(default_factory=dict)
    hafiza: Dict[str, Any]       = field(default_factory=dict)
    kayit_dizini: str             = ""

    # ── Navigasyon ───────────────────────────────────────────────────────
    aktif_sayfa: str = "stok"

    # ── Tema (A2 — Tema Yöneticisi) ──────────────────────────────────────
    tema: str = "dark"   # "dark" | "light"

    # ── Dirty / Otomatik Kaydetme (B2) ───────────────────────────────────
    is_dirty: bool = False
    otomatik_kayit_aralik: int = 300   # saniye (config'den yüklenir)

    # ── Thread güvenliği ──────────────────────────────────────────────────
    # RLock: aynı thread yeniden kilit alabilir (QThread recursive çağrı güvenli)
    _lock: threading.RLock = field(
        default_factory=threading.RLock, init=False, repr=False, compare=False
    )

    # ─────────────────────────────────────────────────────────────────────
    #  Hesaplanan özellikler
    # ─────────────────────────────────────────────────────────────────────

    @property
    def is_loaded(self) -> bool:
        """Aktif proje yüklü mü?"""
        return bool(self.proje_dir)

    @property
    def has_results(self) -> bool:
        """Optimizasyon sonucu var mı?"""
        return bool(self.son_sonuclar)

    @property
    def has_memory(self) -> bool:
        """Bellekte sonuç var mı?"""
        return bool(self.hafiza)

    # ─────────────────────────────────────────────────────────────────────
    #  Veri erişim yardımcıları
    # ─────────────────────────────────────────────────────────────────────

    def get_stok(self) -> List[Dict]:
        """Stok listesini döndürür (boş liste varsayılan)."""
        return self.data.get("stok", [])

    def get_parcalar(self) -> List[Dict]:
        """Parça listesini döndürür (boş liste varsayılan)."""
        return self.data.get("parcalar", [])

    def get_proje_bilgileri(self) -> Dict[str, Any]:
        """Proje meta bilgilerini döndürür."""
        return self.data.get("proje", {})

    def get_proje_ismi(self) -> str:
        """Proje adını döndürür."""
        return self.get_proje_bilgileri().get("proje_ismi", self.proje_adi or "")

    def get_firma_ismi(self) -> str:
        """Firma adını döndürür."""
        return self.get_proje_bilgileri().get("firma_ismi", "")

    # ─────────────────────────────────────────────────────────────────────
    #  Durum değişikliği yardımcıları
    # ─────────────────────────────────────────────────────────────────────

    def mark_dirty(self) -> None:
        """Kaydedilmemiş değişiklik olduğunu işaretle."""
        self.is_dirty = True

    def clear_dirty(self) -> None:
        """Kaydedilmiş olarak işaretle (başarılı kayıt sonrası)."""
        self.is_dirty = False

    def reset_session(self) -> None:
        """Optimizasyon oturum verilerini temizle."""
        with self._lock:
            self.son_sonuclar = {}
            self.hafiza       = {}

    def load_project(self, proje_dir: str, proje_adi: str,
                     data: Dict[str, Any]) -> None:
        """Yeni proje yükle ve oturum verilerini sıfırla (thread-safe)."""
        with self._lock:
            self.proje_dir = proje_dir
            self.proje_adi = proje_adi
            self.data      = data
            self.son_sonuclar = {}
            self.hafiza       = {}

    def unload_project(self) -> None:
        """Aktif projeyi kapat (thread-safe)."""
        with self._lock:
            self.proje_dir = ""
            self.proje_adi = ""
            self.data      = {}
            self.son_sonuclar = {}
            self.hafiza       = {}

    def update_results(self, results: Dict[str, Any]) -> None:
        """Optimizasyon sonuçlarını thread-safe günceller (worker thread'den çağrılabilir)."""
        with self._lock:
            self.son_sonuclar = results

    def get_results(self) -> Dict[str, Any]:
        """Optimizasyon sonuçlarının kopyasını thread-safe döndürür."""
        with self._lock:
            return dict(self.son_sonuclar)

    # ─────────────────────────────────────────────────────────────────────
    #  Teşhis
    # ─────────────────────────────────────────────────────────────────────

    def summary(self) -> str:
        """İnsan okunabilir durum özeti."""
        return (
            f"AppState("
            f"proje='{self.proje_adi}', "
            f"stok={len(self.get_stok())}, "
            f"parcalar={len(self.get_parcalar())}, "
            f"sonuclar={len(self.son_sonuclar)}, "
            f"hafiza={len(self.hafiza)})"
        )

    def __repr__(self) -> str:
        return self.summary()
