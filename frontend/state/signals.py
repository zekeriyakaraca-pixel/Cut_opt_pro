"""
frontend/state/signals.py — Merkezi Sinyal Hub'ı
=================================================
AppSignals; uygulama genelindeki Qt sinyallerini tek noktada toplar.
Loose coupling için observer pattern uygular — bileşenler birbirini
doğrudan çağırmak yerine sinyaller aracılığıyla haberleşir.

Singleton erişim:
    from frontend.state.signals import get_signals
    sigs = get_signals()
    sigs.stok_degisti.connect(my_slot)
    sigs.stok_degisti.emit()

Doğrudan sınıf erişimi:
    from frontend.state.signals import AppSignals
    signals = AppSignals()          # bağımsız örnek
"""

import threading

from PySide6.QtCore import QObject, Signal


class AppSignals(QObject):
    """
    Uygulama geneli sinyal merkezi.

    Her bileşen bu hub'a bağlanarak gevşek bağlantılı
    (loose-coupled) iletişim kurabilir.
    """

    # ── Veri değişiklik sinyalleri ────────────────────────────────────────
    stok_degisti    = Signal()   # stok listesi güncellendi
    parca_degisti   = Signal()   # parça listesi güncellendi
    proje_degisti   = Signal()   # proje meta bilgisi değişti

    # ── Proje yaşam döngüsü ───────────────────────────────────────────────
    proje_yuklendi   = Signal(str)   # proje_dir
    proje_kaydedildi = Signal()
    proje_kapatildi  = Signal()

    # ── Optimizasyon sinyalleri ───────────────────────────────────────────
    optimizasyon_basladi     = Signal()
    optimizasyon_ilerlemesi  = Signal(str, int)   # profil, yuzde (0-100)
    optimizasyon_tamamlandi  = Signal(dict)        # sonuclar dict
    optimizasyon_hatasi      = Signal(str)         # hata mesajı
    optimizasyon_iptal       = Signal()

    # ── Navigasyon sinyalleri ─────────────────────────────────────────────
    sayfa_degisti = Signal(str)   # sayfa anahtarı

    # ── Bildirim sinyali ─────────────────────────────────────────────────
    # mesaj: str, tur: "success" | "warning" | "error" | "info"
    bildirim = Signal(str, str)

    # ── Hata sinyali (A1 — Hata Yönetimi) ────────────────────────────────
    uygulama_hatasi = Signal(str)   # hata mesajı

    # ── Tema sinyali (A2 — Tema Yöneticisi) ──────────────────────────────
    tema_degisti = Signal(str)      # "dark" | "light"

    # ── Dil sinyali — i18n ────────────────────────────────────────────────
    dil_degisti = Signal(str)       # "tr" | "en" — UI retranslate için

    # ── Undo/Redo sinyali (B1 — Undo/Redo Sistemi) ───────────────────────
    # can_undo: bool, can_redo: bool — toolbar/menu için
    undo_stack_degisti = Signal(bool, bool)

    # ── Dirty / Otomatik Kaydetme sinyalleri (B2) ────────────────────────
    dirty_degisti       = Signal(bool)   # True: kaydedilmemiş değişiklik var
    otomatik_kaydedildi = Signal(str)    # recovery dosya yolu
    kurtarma_mevcut     = Signal(str)    # başlangıçta recovery bulunursa — dosya yolu

    # ── C1: Arama & Filtreleme sinyalleri ────────────────────────────────
    arama_degisti  = Signal(str, str)    # sayfa_key, arama_text
    filtre_degisti = Signal(str, dict)   # sayfa_key, filtreler

    # ── C2: Dashboard & İstatistikler sinyalleri ─────────────────────────
    istatistik_guncellendi = Signal(dict)  # istatistik verileri

    # ── C3: Maliyet Takibi sinyalleri ────────────────────────────────────
    maliyet_guncellendi = Signal(dict)  # maliyet verileri

    # ── C4: Batch İşlemler sinyalleri ────────────────────────────────────
    toplu_islem_ilerleme   = Signal(int, int, str)  # current, total, mesaj
    toplu_islem_tamamlandi = Signal(int, list)      # count, errors

    # ── NC1 / Delik Planı sinyalleri ─────────────────────────────────────────
    delikler_degisti   = Signal()     # NC1 import sonrası parça delik verisi güncellendi
    delik_plani_yenile = Signal(str)  # profil adı ile hedefli Delik Planı sayfası yenilemesi


# ── Singleton örneği (double-checked locking — thread-safe) ──────────────
_instance: AppSignals | None = None
_instance_lock = threading.Lock()


def get_signals() -> AppSignals:
    """
    Uygulama geneli singleton AppSignals örneğini döndürür.

    İlk çağrıda oluşturulur; sonraki çağrılar aynı örneği alır.
    QApplication öncesinde çağrılmamalıdır.
    Double-checked locking ile thread-safe yaratım sağlar.
    """
    global _instance
    if _instance is None:
        with _instance_lock:
            if _instance is None:
                _instance = AppSignals()
    return _instance


def reset_signals() -> None:
    """
    Singleton örneği sıfırla (test amaçlı).
    Üretim kodunda kullanmayın.
    """
    global _instance
    _instance = None
