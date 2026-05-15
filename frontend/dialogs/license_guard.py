"""
CutOpt Pro — Lisans Özellik Koruma Modülü
==========================================

Kullanım:
    from frontend.dialogs.license_guard import check_feature, check_limit

    # Özellik kontrolü (batch_import, excel_export, pdf_export)
    if not check_feature(self, self.app, "excel_export"):
        return

    # Limit kontrolü (max_parca, max_proje)
    if not check_limit(self, self.app, "max_parca", len(self.app.data["parcalar"])):
        return
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont


# ─────────────────────────────────────────────
#  PLAN TANIMLARI
# ─────────────────────────────────────────────
PLAN_ETIKETLER = {
    "trial":        "Trial (Deneme Sürümü)",
    "basic":        "Basic",
    "professional": "Professional",
}

PLAN_SIRASI = ["trial", "basic", "professional"]

OZELLIK_BILGI = {
    "excel_export": {
        "ad":           "Excel'e Aktarma",
        "ikon":         "📊",
        "aciklama":     "Kesim raporlarını ve stok verilerini Excel formatında dışa aktarma.",
        "gerekli_plan": "basic",
    },
    "pdf_export": {
        "ad":           "PDF Raporu",
        "ikon":         "📄",
        "aciklama":     "Profesyonel kesim planı PDF raporu oluşturma.",
        "gerekli_plan": "basic",
    },
    "batch_import": {
        "ad":           "Excel / CSV İçe Aktarma",
        "ikon":         "📂",
        "aciklama":     "Stok ve parça listelerini Excel veya CSV dosyasından toplu yükleme\n"
                        "ve sürükle-bırak ile aktarma.",
        "gerekli_plan": "professional",
    },
    "drive_sync": {
        "ad":           "Google Drive Yedekleme",
        "ikon":         "☁️",
        "aciklama":     "Projelerinizi Google Drive'a otomatik yedekleyebilir ve\n"
                        "farklı cihazlardan erişebilirsiniz.",
        "gerekli_plan": "professional",
    },
    "drag_drop": {
        "ad":           "Sürükle-Bırak İçe Aktarma",
        "ikon":         "🖱️",
        "aciklama":     "Excel dosyalarını doğrudan tablo üzerine sürükleyerek\n"
                        "hızlıca içe aktarma özelliği.",
        "gerekli_plan": "professional",
    },
    "max_parca": {
        "ad":           "Parça Limiti",
        "ikon":         "🔩",
        "aciklama":     "Trial sürümünde en fazla 100 parça ekleyebilirsiniz.",
        "gerekli_plan": "basic",
    },
    "max_proje": {
        "ad":           "Proje Limiti",
        "ikon":         "📁",
        "aciklama":     "Trial sürümünde en fazla 5 proje oluşturabilirsiniz.",
        "gerekli_plan": "basic",
    },
}

PLAN_OZELLIKLER = {
    "basic": [
        "✔  Sınırsız proje ve parça",
        "✔  Excel'e aktarma",
        "✔  PDF raporu",
        "✗  Excel/CSV toplu içe aktarma (Professional'da)",
        "✗  Google Drive senkronizasyonu (Professional'da)",
    ],
    "professional": [
        "✔  Sınırsız proje ve parça",
        "✔  Excel'e aktarma",
        "✔  PDF raporu",
        "✔  Excel/CSV toplu içe aktarma (Buton + Sürükle-Bırak)",
        "✔  Google Drive senkronizasyonu",
    ],
}

ILETISIM_MESAJI = "Lisans satın almak veya yükseltme için:\ninfo@cutopro.com  |  0553 587 54 96"


# ─────────────────────────────────────────────
#  PUBLIC API
# ─────────────────────────────────────────────
def _lisans_gecerli_mi(result) -> bool:
    """Lisans durumunun gerçek zamanlı olarak hâlâ geçerli olup olmadığını kontrol eder."""
    if result is None:
        return False
    durum = getattr(result, "durum", "GECERSIZ")
    if durum in ("GECERSIZ", "SURESI_DOLMUS"):
        return False
    # Süre sınırlı lisanslarda kalan gün kontrolü
    kalan = getattr(result, "kalan_gun", 0)
    if durum == "TRIAL" and kalan <= 0:
        return False
    return True


def check_feature(parent, app, feature: str) -> bool:
    """
    Özellik erişim kontrolü — çalışma zamanında lisans süresi de doğrulanır.
    """
    result = getattr(app, "_license_result", None)
    if not _lisans_gecerli_mi(result):
        _goster_yukseltme_dialog(parent, getattr(result, "plan", "trial"), feature)
        return False

    ozellikler = getattr(result, "ozellikler", {})
    izin = ozellikler.get(feature, False)

    if not izin:
        _goster_yukseltme_dialog(parent, result.plan, feature)
        return False
    return True


def check_limit(parent, app, limit_key: str, mevcut: int) -> bool:
    """
    Sayısal limit kontrolü (max_parca, max_proje) — çalışma zamanı lisans doğrulaması dahil.
    """
    result = getattr(app, "_license_result", None)
    if not _lisans_gecerli_mi(result):
        _goster_limit_dialog(parent, getattr(result, "plan", "trial"), limit_key, 0)
        return False

    ozellikler = getattr(result, "ozellikler", {})
    limit = ozellikler.get(limit_key, -1)

    if limit > 0 and mevcut >= limit:
        _goster_limit_dialog(parent, result.plan, limit_key, limit)
        return False
    return True


# ─────────────────────────────────────────────
#  DIALOG YARDIMCILARı
# ─────────────────────────────────────────────
def _goster_yukseltme_dialog(parent, mevcut_plan: str, feature: str):
    bilgi = OZELLIK_BILGI.get(feature, {
        "ad": feature, "ikon": "🔒",
        "aciklama": "Bu özellik mevcut planınızda kullanılamaz.",
        "gerekli_plan": "professional",
    })
    dlg = _UpgradeDialog(parent, mevcut_plan, bilgi, limit_mesaji=None)
    dlg.exec()


def _goster_limit_dialog(parent, mevcut_plan: str, limit_key: str, limit: int):
    bilgi = OZELLIK_BILGI.get(limit_key, {
        "ad": limit_key, "ikon": "⚠️",
        "aciklama": f"Mevcut planınızda maksimum {limit} öğeye ulaştınız.",
        "gerekli_plan": "basic",
    })
    limit_mesaji = f"Mevcut planınızda maksimum {limit} {bilgi['ad'].lower()} bulunabilir."
    dlg = _UpgradeDialog(parent, mevcut_plan, bilgi, limit_mesaji=limit_mesaji)
    dlg.exec()


# ─────────────────────────────────────────────
#  YÜKSELTME DIALOG UI
# ─────────────────────────────────────────────
class _UpgradeDialog(QDialog):
    _KOYU = "#0a1220"
    _YUZEY = "#111c2e"
    _YUZEY2 = "#1a2744"
    _VURGU = "#3b82f6"
    _VURGU2 = "#60a5fa"
    _UYARI = "#f97316"
    _METIN = "#e2e8f0"
    _METIN2 = "#94a3b8"
    _BASARI = "#34d399"
    _BORDER = "#1e3a5f"

    def __init__(self, parent, mevcut_plan: str, bilgi: dict, limit_mesaji):
        super().__init__(parent)
        self._plan = mevcut_plan
        self._bilgi = bilgi
        self._limit_mesaji = limit_mesaji
        self._build()

    def _build(self):
        self.setWindowTitle("CutOpt Pro — Lisans Kısıtlaması")
        self.setModal(True)
        self.setFixedWidth(480)
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {self._KOYU};
                color: {self._METIN};
            }}
            QLabel {{ color: {self._METIN}; background: transparent; }}
            QFrame {{ border: none; }}
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Başlık bandı ──────────────────────────────
        baslik_frame = QFrame()
        baslik_frame.setStyleSheet(
            f"background-color: {self._YUZEY}; "
            f"border-bottom: 2px solid {self._UYARI};"
        )
        baslik_layout = QHBoxLayout(baslik_frame)
        baslik_layout.setContentsMargins(20, 16, 20, 16)

        ikon = QLabel(self._bilgi.get("ikon", "🔒"))
        ikon.setFont(QFont("Segoe UI", 22))
        ikon.setFixedWidth(44)

        baslik_col = QVBoxLayout()
        baslik_col.setSpacing(2)

        baslik_lbl = QLabel("Bu Özellik Kısıtlı")
        baslik_lbl.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        baslik_lbl.setStyleSheet(f"color: {self._UYARI};")

        ozellik_lbl = QLabel(self._bilgi.get("ad", ""))
        ozellik_lbl.setFont(QFont("Segoe UI", 10))
        ozellik_lbl.setStyleSheet(f"color: {self._METIN2};")

        baslik_col.addWidget(baslik_lbl)
        baslik_col.addWidget(ozellik_lbl)

        baslik_layout.addWidget(ikon)
        baslik_layout.addLayout(baslik_col)
        baslik_layout.addStretch()

        root.addWidget(baslik_frame)

        # ── İçerik ────────────────────────────────────
        icerik = QVBoxLayout()
        icerik.setContentsMargins(24, 20, 24, 20)
        icerik.setSpacing(16)

        # Mevcut plan etiketi
        plan_lbl = QLabel(
            f"Mevcut planınız:  "
            f"<b style='color:{self._VURGU2};'>"
            f"{PLAN_ETIKETLER.get(self._plan, self._plan)}</b>"
        )
        plan_lbl.setTextFormat(Qt.TextFormat.RichText)
        plan_lbl.setFont(QFont("Segoe UI", 10))
        icerik.addWidget(plan_lbl)

        # Açıklama (limit mesajı öncelikli)
        aciklama_metin = self._limit_mesaji or self._bilgi.get("aciklama", "")
        if aciklama_metin:
            aciklama_lbl = QLabel(aciklama_metin)
            aciklama_lbl.setWordWrap(True)
            aciklama_lbl.setFont(QFont("Segoe UI", 9))
            aciklama_lbl.setStyleSheet(
                f"color: {self._METIN2}; "
                f"background: {self._YUZEY2}; "
                f"border: 1px solid {self._BORDER}; "
                "border-radius: 6px; padding: 10px;"
            )
            icerik.addWidget(aciklama_lbl)

        # Gerekli plan ve özellikleri
        gerekli = self._bilgi.get("gerekli_plan", "basic")
        gerekli_etiket = PLAN_ETIKETLER.get(gerekli, gerekli)

        yukselt_lbl = QLabel(
            f"<b style='color:{self._BASARI};'>{gerekli_etiket}</b> "
            f"planı ile bu özelliği kullanabilirsiniz:"
        )
        yukselt_lbl.setTextFormat(Qt.TextFormat.RichText)
        yukselt_lbl.setFont(QFont("Segoe UI", 10))
        icerik.addWidget(yukselt_lbl)

        # Plan özellikleri listesi
        ozellik_frame = QFrame()
        ozellik_frame.setStyleSheet(
            f"background: {self._YUZEY}; "
            f"border: 1px solid {self._BORDER}; "
            "border-radius: 8px;"
        )
        ozellik_layout = QVBoxLayout(ozellik_frame)
        ozellik_layout.setContentsMargins(14, 12, 14, 12)
        ozellik_layout.setSpacing(5)

        for satir in PLAN_OZELLIKLER.get(gerekli, []):
            renk = self._BASARI if satir.startswith("✔") else self._METIN2
            satir_lbl = QLabel(satir)
            satir_lbl.setFont(QFont("Segoe UI", 9))
            satir_lbl.setStyleSheet(f"color: {renk};")
            ozellik_layout.addWidget(satir_lbl)

        icerik.addWidget(ozellik_frame)

        # İletişim bilgisi
        iletisim_frame = QFrame()
        iletisim_frame.setStyleSheet(
            f"background: {self._YUZEY2}; "
            f"border: 1px solid {self._VURGU}; "
            "border-radius: 6px;"
        )
        iletisim_layout = QVBoxLayout(iletisim_frame)
        iletisim_layout.setContentsMargins(14, 10, 14, 10)

        iletisim_lbl = QLabel(ILETISIM_MESAJI)
        iletisim_lbl.setFont(QFont("Segoe UI", 9))
        iletisim_lbl.setStyleSheet(f"color: {self._VURGU2};")
        iletisim_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        iletisim_layout.addWidget(iletisim_lbl)

        icerik.addWidget(iletisim_frame)

        # ── Kapat butonu ──────────────────────────────
        btn_layout = QHBoxLayout()
        btn_layout.setContentsMargins(0, 4, 0, 0)
        btn_layout.addStretch()

        kapat_btn = QPushButton("Anladım")
        kapat_btn.setFixedSize(110, 36)
        kapat_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        kapat_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {self._VURGU};
                color: white;
                border: none;
                border-radius: 6px;
                font-size: 10pt;
                font-weight: bold;
            }}
            QPushButton:hover {{ background-color: {self._VURGU2}; }}
        """)
        kapat_btn.clicked.connect(self.accept)
        btn_layout.addWidget(kapat_btn)

        icerik.addLayout(btn_layout)

        root.addLayout(icerik)
