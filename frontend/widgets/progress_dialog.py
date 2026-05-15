"""
frontend/widgets/progress_dialog.py — İlerleme Dialog Widget'ı
"""
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout,
    QLabel, QProgressBar, QPushButton, QTextEdit
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont

from backend.config import RENKLER


class ProgressDialog(QDialog):
    """Toplu işlemler için ilerleme göstergesi dialog'u."""

    iptal_istendi = Signal()

    def __init__(self, parent=None, baslik: str = "İşlem Devam Ediyor..."):
        super().__init__(parent)
        self.setWindowTitle(baslik)
        self.setModal(True)
        self.setFixedSize(500, 280)
        self.setStyleSheet(f"background: {RENKLER['surface']};")
        self._iptal_edildi = False
        self._build()

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)

        # Başlık
        self.baslik_lbl = QLabel("İşlem başlatılıyor...")
        self.baslik_lbl.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        self.baslik_lbl.setStyleSheet(f"color: {RENKLER['text']};")
        layout.addWidget(self.baslik_lbl)

        # İlerleme çubuğu
        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setStyleSheet(f"""
            QProgressBar {{
                border: 1px solid {RENKLER['border']};
                border-radius: 4px;
                text-align: center;
                background: {RENKLER['bg']};
                color: {RENKLER['text']};
                font-size: 10pt;
                height: 24px;
            }}
            QProgressBar::chunk {{
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 {RENKLER['accent']},
                    stop:1 {RENKLER['accent2']}
                );
                border-radius: 3px;
            }}
        """)
        layout.addWidget(self.progress_bar)

        # Durum mesajı
        self.durum_lbl = QLabel("")
        self.durum_lbl.setStyleSheet(f"color: {RENKLER['text2']}; font-size: 9pt;")
        self.durum_lbl.setWordWrap(True)
        layout.addWidget(self.durum_lbl)

        # Hata/Detay log alanı (başlangıçta gizli)
        self.log_area = QTextEdit()
        self.log_area.setReadOnly(True)
        self.log_area.setMaximumHeight(100)
        self.log_area.setStyleSheet(f"""
            QTextEdit {{
                background: {RENKLER['bg']};
                color: {RENKLER['text2']};
                border: 1px solid {RENKLER['border']};
                border-radius: 4px;
                font-family: 'Consolas', monospace;
                font-size: 8pt;
                padding: 6px;
            }}
        """)
        self.log_area.setVisible(False)
        layout.addWidget(self.log_area)

        layout.addStretch()

        # Alt butonlar
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.iptal_btn = QPushButton("İptal")
        self.iptal_btn.setFixedWidth(100)
        self.iptal_btn.setStyleSheet(f"""
            QPushButton {{
                background: {RENKLER['danger']};
                color: white;
                border: none;
                border-radius: 4px;
                padding: 8px 16px;
                font-size: 10pt;
            }}
            QPushButton:hover {{
                background: {RENKLER['danger-hover']};
            }}
            QPushButton:disabled {{
                background: {RENKLER['surface2']};
                color: {RENKLER['text2']};
            }}
        """)
        self.iptal_btn.clicked.connect(self._on_iptal)
        btn_layout.addWidget(self.iptal_btn)

        self.kapat_btn = QPushButton("Kapat")
        self.kapat_btn.setFixedWidth(100)
        self.kapat_btn.setStyleSheet(f"""
            QPushButton {{
                background: {RENKLER['success']};
                color: white;
                border: none;
                border-radius: 4px;
                padding: 8px 16px;
                font-size: 10pt;
            }}
            QPushButton:hover {{
                background: {RENKLER['success-hover']};
            }}
        """)
        self.kapat_btn.clicked.connect(self.accept)
        self.kapat_btn.setVisible(False)  # Başlangıçta gizli
        btn_layout.addWidget(self.kapat_btn)

        layout.addLayout(btn_layout)

    def set_progress(self, current: int, total: int = 100, message: str = ""):
        """İlerleme durumunu günceller."""
        if total > 0:
            percent = int((current / total) * 100)
            self.progress_bar.setValue(percent)
            self.progress_bar.setFormat(f"{current}/{total} ({percent}%)")
        else:
            self.progress_bar.setValue(0)

        if message:
            self.durum_lbl.setText(message)

    def add_log(self, message: str):
        """Log alanına mesaj ekler."""
        if not self.log_area.isVisible():
            self.log_area.setVisible(True)
            self.setFixedSize(500, 400)  # Dialog'u büyüt

        self.log_area.append(message)

    def finish(self, summary: str, errors: list = None):
        """İşlemi tamamlar ve özet gösterir."""
        self.progress_bar.setValue(100)
        self.baslik_lbl.setText("İşlem Tamamlandı ✓")
        self.baslik_lbl.setStyleSheet(f"color: {RENKLER['success']};")
        self.durum_lbl.setText(summary)

        if errors:
            self.add_log("=== HATALAR ===")
            for error in errors:
                self.add_log(f"• {error}")

        self.iptal_btn.setVisible(False)
        self.kapat_btn.setVisible(True)

    def fail(self, error_message: str):
        """İşlem başarısız olduğunda çağrılır."""
        self.baslik_lbl.setText("İşlem Başarısız ✗")
        self.baslik_lbl.setStyleSheet(f"color: {RENKLER['danger']};")
        self.durum_lbl.setText(error_message)
        self.add_log(f"HATA: {error_message}")

        self.iptal_btn.setVisible(False)
        self.kapat_btn.setVisible(True)

    def _on_iptal(self):
        """İptal butonuna tıklandığında."""
        self._iptal_edildi = True
        self.iptal_btn.setEnabled(False)
        self.iptal_btn.setText("İptal ediliyor...")
        self.durum_lbl.setText("İşlem iptal ediliyor, lütfen bekleyin...")
        self.iptal_istendi.emit()

    def is_cancelled(self) -> bool:
        """İptal edilip edilmediğini kontrol eder."""
        return self._iptal_edildi
