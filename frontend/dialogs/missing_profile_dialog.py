import json
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QDoubleSpinBox, QFormLayout, QMessageBox
)
from backend.config import RENKLER

class MissingProfileDialog(QDialog):
    def __init__(self, cinsi, parent=None):
        super().__init__(parent)
        self.cinsi = cinsi
        self.setWindowTitle(f"Eksik Profil Verisi: {cinsi}")
        self.resize(350, 250)
        self.setStyleSheet(f"background: {RENKLER.get('bg', '#090a0f')}; color: {RENKLER.get('text', 'white')};")
        
        self.dims = {}
        self._build_ui()
        
    def _build_ui(self):
        lay = QVBoxLayout(self)
        
        lbl_info = QLabel(f"<b>{self.cinsi}</b> profilinin boyut bilgileri veritabanında bulunamadı.\nLütfen CNC makinesine aktarabilmek için aşağıdaki ölçüleri milimetre (mm) cinsinden giriniz:")
        lbl_info.setWordWrap(True)
        lay.addWidget(lbl_info)
        
        form = QFormLayout()
        
        self.sp_h = QDoubleSpinBox()
        self.sp_h.setRange(0, 5000)
        self.sp_h.setSuffix(" mm")
        form.addRow("Yükseklik (h):", self.sp_h)
        
        self.sp_b = QDoubleSpinBox()
        self.sp_b.setRange(0, 5000)
        self.sp_b.setSuffix(" mm")
        form.addRow("Genişlik (b):", self.sp_b)
        
        self.sp_tw = QDoubleSpinBox()
        self.sp_tw.setRange(0, 500)
        self.sp_tw.setSuffix(" mm")
        form.addRow("Gövde Kalınlığı (tw):", self.sp_tw)
        
        self.sp_tf = QDoubleSpinBox()
        self.sp_tf.setRange(0, 500)
        self.sp_tf.setSuffix(" mm")
        form.addRow("Flanş Kalınlığı (tf):", self.sp_tf)
        
        lay.addLayout(form)
        
        h_btn = QHBoxLayout()
        btn_ok = QPushButton("Kaydet ve Devam Et")
        btn_ok.clicked.connect(self.accept)
        btn_ok.setStyleSheet(f"background: {RENKLER.get('success', '#10b981')}; color: white; padding: 6px; border-radius: 4px;")
        
        btn_cancel = QPushButton("İptal")
        btn_cancel.clicked.connect(self.reject)
        btn_cancel.setStyleSheet(f"background: {RENKLER.get('danger', '#ef4444')}; color: white; padding: 6px; border-radius: 4px;")
        
        h_btn.addWidget(btn_cancel)
        h_btn.addWidget(btn_ok)
        lay.addLayout(h_btn)
        
    def accept(self):
        if self.sp_h.value() == 0 or self.sp_b.value() == 0 or self.sp_tw.value() == 0 or self.sp_tf.value() == 0:
            QMessageBox.warning(self, "Hata", "Lütfen tüm ölçüleri sıfırdan büyük giriniz.")
            return
            
        self.dims = {
            "h": self.sp_h.value(),
            "b": self.sp_b.value(),
            "tw": self.sp_tw.value(),
            "tf": self.sp_tf.value()
        }
        super().accept()
