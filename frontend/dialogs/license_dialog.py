"""
CutOpt Pro — Lisans Aktivasyon Dialogu
======================================

Kullanıcının .lic dosyası yüklemesi için arayüz.

Özellikler:
- Lisans dosyası seçme
- Lisans bilgilerini görüntüleme
- Trial bilgilendirmesi
- Makine ID gösterimi (destek için)
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFileDialog, QTextEdit, QFrame,
    QMessageBox, QGroupBox
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

from backend.config import RENKLER
from backend.utils.license_manager import LicenseManager, get_machine_id
from frontend.widgets import qt_btn


class LicenseDialog(QDialog):
    """Lisans aktivasyon dialogu."""

    def __init__(self, parent=None, trial_info: dict = None):
        """
        Args:
            parent: Ana pencere
            trial_info: Trial bilgisi {"kalan_gun": int, "mesaj": str}
        """
        super().__init__(parent)
        self.license_manager = LicenseManager()
        self.trial_info = trial_info or {}
        self.selected_file = None

        self.setWindowTitle("CutOpt Pro — Lisans Aktivasyonu")
        self.setMinimumWidth(650)
        self.setMinimumHeight(500)
        self.setStyleSheet(f"background: {RENKLER['bg']};")

        self._build_ui()

    def _build_ui(self):
        """Arayüzü oluşturur."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)

        # ── Başlık
        baslik = QLabel("🔐 Lisans Aktivasyonu")
        baslik.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        baslik.setStyleSheet(f"color: {RENKLER['text']}; background: transparent;")
        layout.addWidget(baslik)

        # ── Trial Bilgi Kutusu (varsa)
        if self.trial_info.get("kalan_gun", 0) > 0:
            trial_box = self._create_trial_info_box()
            layout.addWidget(trial_box)

        # ── Açıklama
        aciklama = QLabel(
            "Lisans dosyanızı (.lic) seçerek ürünü aktive edebilirsiniz.\n"
            "Lisans dosyanız yoksa info@cutopro.com adresinden veya 0553 587 54 96 numarasından ulaşabilirsiniz.\n\n"
            "<b>Planlar:</b> Basic (Yıllık) · Professional (Yıllık)"
        )
        aciklama.setWordWrap(True)
        aciklama.setStyleSheet(f"color: {RENKLER['text2']}; font-size: 10pt; background: transparent;")
        layout.addWidget(aciklama)

        # ── Lisans Dosyası Seçim
        file_group = QGroupBox("Lisans Dosyası")
        file_group.setStyleSheet(f"""
            QGroupBox {{
                color: {RENKLER['accent2']};
                font-weight: bold;
                border: 1px solid {RENKLER['border']};
                border-radius: 6px;
                margin-top: 8px;
                padding-top: 12px;
                background: {RENKLER['surface']};
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                subcontrol-position: top left;
                left: 10px;
                padding: 0 5px;
            }}
        """)
        file_layout = QVBoxLayout(file_group)
        file_layout.setSpacing(8)

        self.file_label = QLabel("Henüz seçilmedi")
        self.file_label.setStyleSheet(f"color: {RENKLER['text2']}; font-style: italic; background: transparent; border: none;")
        file_layout.addWidget(self.file_label)

        select_btn = qt_btn(self, "📂 Lisans Dosyası Seç (.lic)", self._select_license_file, RENKLER["accent"])
        file_layout.addWidget(select_btn)

        layout.addWidget(file_group)

        # ── Lisans Önizleme
        preview_group = QGroupBox("Lisans Bilgileri")
        preview_group.setStyleSheet(f"""
            QGroupBox {{
                color: {RENKLER['accent2']};
                font-weight: bold;
                border: 1px solid {RENKLER['border']};
                border-radius: 6px;
                margin-top: 8px;
                padding-top: 12px;
                background: {RENKLER['surface']};
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                subcontrol-position: top left;
                left: 10px;
                padding: 0 5px;
            }}
        """)
        preview_layout = QVBoxLayout(preview_group)

        self.preview_text = QTextEdit()
        self.preview_text.setReadOnly(True)
        self.preview_text.setMinimumHeight(150)
        self.preview_text.setStyleSheet(f"""
            QTextEdit {{
                background: {RENKLER['surface2']};
                color: {RENKLER['text']};
                border: 1px solid {RENKLER['border']};
                border-radius: 4px;
                padding: 10px;
                font-family: 'Consolas', monospace;
                font-size: 9pt;
            }}
        """)
        self.preview_text.setPlainText("Lisans dosyası seçildiğinde bilgiler burada görünecektir.")
        preview_layout.addWidget(self.preview_text)

        layout.addWidget(preview_group)

        # ── Makine ID (Destek için)
        machine_id_box = self._create_machine_id_box()
        layout.addWidget(machine_id_box)

        layout.addStretch()

        # ── Alt Butonlar
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(8)

        trial_btn = qt_btn(self, "Trial ile Devam Et", self._continue_trial, RENKLER["surface2"])
        activate_btn = qt_btn(self, "✓ Lisansı Aktive Et", self._activate_license, RENKLER["success"])
        cancel_btn = qt_btn(self, "✕ İptal", self.reject, RENKLER["danger"])

        self.activate_btn = activate_btn
        self.activate_btn.setEnabled(False)  # Dosya seçilince aktif olacak

        btn_layout.addWidget(trial_btn)
        btn_layout.addStretch()
        btn_layout.addWidget(activate_btn)
        btn_layout.addWidget(cancel_btn)

        layout.addLayout(btn_layout)

    def _create_trial_info_box(self) -> QFrame:
        """Trial bilgi kutusunu oluşturur."""
        box = QFrame()
        box.setStyleSheet(f"""
            QFrame {{
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 {RENKLER['surface2']},
                    stop:1 {RENKLER['surface']}
                );
                border-left: 4px solid {RENKLER['orange']};
                border-radius: 6px;
                padding: 12px;
            }}
        """)

        layout = QVBoxLayout(box)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(4)

        title = QLabel("📅 Trial Modu Aktif")
        title.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        title.setStyleSheet(f"color: {RENKLER['orange']}; background: transparent;")
        layout.addWidget(title)

        kalan = self.trial_info.get("kalan_gun", 0)
        mesaj_text = f"{kalan} gün trial süreniz kalmıştır."
        mesaj = QLabel(mesaj_text)
        mesaj.setStyleSheet(f"color: {RENKLER['text']}; font-size: 10pt; background: transparent;")
        layout.addWidget(mesaj)

        kisitlar = QLabel(
            "Trial kısıtlamaları:\n"
            "  • Maksimum 5 proje\n"
            "  • Maksimum 100 parça sınırı\n"
            "  • Excel/PDF export kapalı\n"
            "  • Sürükle-bırak kapalı"
        )
        kisitlar.setStyleSheet(f"color: {RENKLER['text2']}; font-size: 9pt; background: transparent;")
        layout.addWidget(kisitlar)

        return box

    def _create_machine_id_box(self) -> QGroupBox:
        """Makine ID bilgi kutusunu oluşturur."""
        box = QGroupBox("Makine Kimliği (Destek İçin)")
        box.setStyleSheet(f"""
            QGroupBox {{
                color: {RENKLER['text2']};
                font-size: 9pt;
                border: 1px solid {RENKLER['border']};
                border-radius: 4px;
                margin-top: 6px;
                padding-top: 10px;
                background: {RENKLER['surface2']};
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                subcontrol-position: top left;
                left: 8px;
                padding: 0 4px;
            }}
        """)

        layout = QVBoxLayout(box)
        layout.setContentsMargins(10, 8, 10, 8)

        mid = get_machine_id()
        mid_layout = QHBoxLayout()
        
        mid_label = QLabel(f"Bu bilgisayarın makine ID'si: <b>{mid}</b>")
        mid_label.setStyleSheet(f"color: {RENKLER['text']}; font-size: 9pt; background: transparent;")
        mid_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        mid_layout.addWidget(mid_label)
        mid_layout.addStretch()
        
        copy_btn = qt_btn(self, "Kopyala", lambda: self._kopyala_mid(mid), RENKLER["accent2"])
        copy_btn.setFixedSize(60, 24)
        mid_layout.addWidget(copy_btn)

        layout.addLayout(mid_layout)

        bilgi = QLabel("Lisans dosyası bu bilgisayara kilitlidir. Lisans almak için: info@cutopro.com")
        bilgi.setStyleSheet(f"color: {RENKLER['text2']}; font-size: 8pt; background: transparent;")
        layout.addWidget(bilgi)

        return box

    def _kopyala_mid(self, mid_text):
        try:
            from PySide6.QtGui import QClipboard, QGuiApplication
            QGuiApplication.clipboard().setText(mid_text)
            from frontend.widgets import toast
            toast(self, "Makine ID kopyalandı", "success")
        except:
            QMessageBox.information(self, "Kopyalandı", "Makine ID kopyalandı:\n" + mid_text)

    def _select_license_file(self):
        """Lisans dosyası seçme dialogu."""
        dosya, _ = QFileDialog.getOpenFileName(
            self,
            "Lisans Dosyası Seç",
            "",
            "Lisans Dosyaları (*.lic);;Tüm Dosyalar (*)"
        )

        if not dosya:
            return

        self.selected_file = dosya
        self.file_label.setText(dosya)
        self.file_label.setStyleSheet(f"color: {RENKLER['success']}; background: transparent; border: none;")

        # Önizleme yükle
        self._load_preview(dosya)

        # Aktive et butonunu aç
        self.activate_btn.setEnabled(True)

    def _load_preview(self, dosya: str):
        """Lisans dosyasını önizler."""
        try:
            import json
            with open(dosya, "r", encoding="utf-8") as f:
                data = json.load(f)

            # Hassas bilgileri gizle
            preview_data = {
                "Lisans No": data.get("lisans_no", "—"),
                "Müşteri": data.get("musteri_adi", "—"),
                "E-posta": data.get("email", "—"),
                "Plan": data.get("plan", "—").upper(),
                "Son Kullanma": data.get("son_kullanma", "—"),
                "Makine ID": data.get("makine_id", "—")[:8] + "...",  # Kısalt
            }

            # Özellikler
            ozellikler = data.get("ozellikler", {})
            if ozellikler:
                preview_data["Özellikler"] = ""
                for k, v in ozellikler.items():
                    if isinstance(v, bool):
                        preview_data["Özellikler"] += f"\n  • {k}: {'✓' if v else '✗'}"
                    elif isinstance(v, int) and v == -1:
                        preview_data["Özellikler"] += f"\n  • {k}: Sınırsız"
                    else:
                        preview_data["Özellikler"] += f"\n  • {k}: {v}"

            # Formatla
            text = ""
            for k, v in preview_data.items():
                text += f"{k:15}: {v}\n"

            self.preview_text.setPlainText(text)

        except Exception as e:
            self.preview_text.setPlainText(f"Dosya okunamadı:\n{e}")

    def _activate_license(self):
        """Seçili lisansı aktive eder."""
        if not self.selected_file:
            QMessageBox.warning(self, "Uyarı", "Lütfen önce bir lisans dosyası seçin.")
            return

        basarili, mesaj = self.license_manager.yukle_lisans(self.selected_file)

        if basarili:
            QMessageBox.information(
                self,
                "Başarılı",
                f"Lisans başarıyla aktive edildi!\n\n{mesaj}\n\nProgram yeniden başlatılacak."
            )
            self.accept()
        else:
            QMessageBox.critical(
                self,
                "Lisans Hatası",
                f"Lisans aktive edilemedi:\n\n{mesaj}"
            )

    def _continue_trial(self):
        """Trial ile devam eder."""
        kalan = self.trial_info.get("kalan_gun", 0)

        if kalan <= 0:
            QMessageBox.warning(
                self,
                "Trial Süresi Doldu",
                "Trial süreniz dolmuştur.\nDevam etmek için lisans satın almanız gerekmektedir."
            )
            return

        cevap = QMessageBox.question(
            self,
            "Trial ile Devam",
            f"Trial modu ile devam etmek istediğinizden emin misiniz?\n\n"
            f"Kalan süre: {kalan} gün\n"
            f"Kısıtlamalar: 5 proje, 100 parça, Excel/PDF export kapalı",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if cevap == QMessageBox.StandardButton.Yes:
            self.reject()  # Dialog'u kapat, trial devam etsin
