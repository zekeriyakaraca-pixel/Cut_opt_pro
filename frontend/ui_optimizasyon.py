"""
qt_optimizasyon.py — PySide6 Kesim Optimizasyonu sayfası
=========================================================
Tkinter ui_optimizasyon.py karşılığı.
"""

import os
import math
from collections import defaultdict
from datetime import datetime

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QFormLayout,
    QLabel, QLineEdit, QComboBox, QTextEdit, QFrame,
    QDialog, QDialogButtonBox, QScrollArea, QGroupBox,
    QRadioButton, QButtonGroup, QCheckBox, QPushButton,
    QTabWidget, QFileDialog, QProgressBar,
    QMessageBox, QSizePolicy, QSpacerItem, QAbstractScrollArea
)
from PySide6.QtCore import Qt, QRectF, QPointF, QThread, Signal, QTimer
from PySide6.QtGui import (
    QFont, QColor, QPainter, QPen, QBrush,
    QPainterPath, QFontMetrics
)

from backend.config import RENKLER, profil_tip_belirle, STANDART_BOYLAR_TIPLER
from backend.log import log
from controllers.optimizasyon_controller import OptimizasyonController
from backend.veri import sync_stok
from backend.algoritma import (
    optimize_kesim,
    rapor_olustur,
    operator_karti_olustur,
    kesim_raporu_profil,
    birlesik_rapor_profil,
    kesim_uzunluk,
    kesim_poz,
)
from backend.excel_io import excel_export
from backend.pdf_export import (
    pdf_kesim_karti_olustur,
    pdf_malzeme_listesi_olustur,
    pdf_gorsel_kesim_plani
)
from backend.dogrula import uyumsuzluk_kontrol
from backend.i18n import tr
from frontend.widgets import qt_btn, qt_icon_btn, qt_action_btn, APP_STYLE, StandartBoySecici, toast
from frontend.dialogs.license_guard import check_feature
from frontend.state.signals import get_signals


# ─────────────────────────────────────────────
#  RENK PALETİ (Görsel Plan)
# ─────────────────────────────────────────────
_POZ_RENKLER = [
    "#2d7dd2", "#43a87a", "#e0852a", "#9b59b6", "#e05252",
    "#1abc9c", "#f39c12", "#2980b9", "#8e44ad", "#27ae60",
    "#c0392b", "#16a085", "#d35400", "#7f8c8d", "#2c3e50",
]


# ─────────────────────────────────────────────
#  GÖRSEL PLAN WİDGET — QPainter tabanlı
# ─────────────────────────────────────────────
class GorselPlanWidget(QWidget):
    """Kesim planını renkli blok şeritler olarak çizer."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._sonuclar  = {}   # {profil: [cubuk_dict, ...]}
        self._profil    = ""
        self._poz_renk  = {}
        self.setMinimumHeight(100)
        self.setSizePolicy(QSizePolicy.Policy.Expanding,
                           QSizePolicy.Policy.Expanding)

    def set_data(self, sonuclar: dict, profil: str):
        self._sonuclar = sonuclar
        self._profil   = profil
        # Poz → renk eşlemesi
        tum_pozlar = []
        for cb in sonuclar.get(profil, []):
            for item in cb.get("kesimler", []):
                pz = kesim_poz(item)
                if pz not in tum_pozlar:
                    tum_pozlar.append(pz)
        self._poz_renk = {
            pz: _POZ_RENKLER[i % len(_POZ_RENKLER)]
            for i, pz in enumerate(tum_pozlar)
        }
        self._hesapla_yukseklik()
        self.update()

    def _hesapla_yukseklik(self):
        cubuklar = self._sonuclar.get(self._profil, [])
        gruplar  = self._grupla(cubuklar)
        CUBUK_H  = 36
        BOSLUK   = 10
        UST_PAD  = 16
        ALT_PAD  = 40
        h = UST_PAD + len(gruplar) * (CUBUK_H + BOSLUK) + ALT_PAD
        self.setMinimumHeight(max(100, h))

    def poz_renk(self) -> dict:
        return self._poz_renk

    @staticmethod
    def _grupla(cubuklar):
        grp = {}
        for cb in cubuklar:
            anahtar = (cb.get("stok_boyu", 6000),
                       tuple(sorted(cb["kesimler"], key=lambda x: -kesim_uzunluk(x))))
            grp.setdefault(anahtar, []).append(cb)
        return sorted(
            [(len(v), v[0]) for v in grp.values()],
            key=lambda x: -x[0]
        )

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        W        = self.width()
        cubuklar = self._sonuclar.get(self._profil, [])
        gruplar  = self._grupla(cubuklar)

        if not gruplar:
            p.setPen(QColor(RENKLER["text2"]))
            p.setFont(QFont("Segoe UI", 10))
            p.drawText(20, 30, "Optimizasyon yapılmadı.")
            p.end()
            return

        # EN UZUN STOK BOYUNU BUL
        max_stok_boyu = max(cb.get("stok_boyu", 6000) for cb in cubuklar) if cubuklar else 6000

        SOL_PAD      = 110
        SAG_PAD      = 72
        CUBUK_H      = 36
        BOSLUK       = 10
        UST_PAD      = 16
        ciz_genislik = W - SOL_PAD - SAG_PAD - 16
        # Skala en uzun stok boyuna göre
        skala        = ciz_genislik / max_stok_boyu

        visible_rect = event.rect()

        for idx, (adet, cb) in enumerate(gruplar):
            y_top = UST_PAD + idx * (CUBUK_H + BOSLUK)

            # Viewport clipping: görünür alanın dışındaki satırları atla
            if y_top > visible_rect.bottom():
                break
            if y_top + CUBUK_H < visible_rect.top():
                continue

            y_mid = y_top + CUBUK_H // 2

            # Sol etiket
            p.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            if adet > 1:
                # Çubuk no aralığı
                grp_key = (cb.get("stok_boyu", max_stok_boyu),
                           tuple(sorted(cb["kesimler"], key=lambda x: -kesim_uzunluk(x))))
                no_list = [str(x["cubuk_no"])
                           for x in self._sonuclar[self._profil]
                           if (x.get("stok_boyu", max_stok_boyu),
                               tuple(sorted(x["kesimler"], key=lambda x: -kesim_uzunluk(x)))) == grp_key]
                p.setPen(QColor(RENKLER["accent2"]))
                p.drawText(0, y_top, SOL_PAD - 6, CUBUK_H // 2,
                           Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                           f"×{adet}")
                p.setPen(QColor(RENKLER["text2"]))
                p.setFont(QFont("Segoe UI", 7))
                no_str = f"#{no_list[0]}-{no_list[-1]}" if len(no_list) > 2 \
                         else " #" + ",".join(no_list)
                p.drawText(0, y_top + CUBUK_H // 2, SOL_PAD - 6, CUBUK_H // 2,
                           Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                           no_str)
            else:
                p.setPen(QColor(RENKLER["text2"]))
                p.drawText(0, y_top, SOL_PAD - 6, CUBUK_H,
                           Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                           f"#{cb['cubuk_no']}")

            # Bu çubuğun stok boyu
            cubuk_stok_boyu = cb.get("stok_boyu", max_stok_boyu)
            # Normalize edilmiş genişlik
            cubuk_gercek_genislik = round(cubuk_stok_boyu * skala)

            # Arkaplan (stok boyu - normalize edilmiş)
            p.setPen(QPen(QColor(RENKLER["border"]), 1))
            p.setBrush(QBrush(QColor(RENKLER["surface2"])))
            p.drawRect(SOL_PAD, y_top, cubuk_gercek_genislik, CUBUK_H)

            x_kur = SOL_PAD
            poz_adet = {}
            for item in cb["kesimler"]:
                u = kesim_uzunluk(item)
                pz = kesim_poz(item)
                poz_adet[(u, pz)] = poz_adet.get((u, pz), 0) + 1
            gosterildi = set()

            for item in cb["kesimler"]:
                uzunluk = kesim_uzunluk(item)
                poz = kesim_poz(item)
                blok_w = max(2, round(uzunluk * skala))
                renk   = QColor(self._poz_renk.get(poz, "#888888"))

                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QBrush(renk))
                p.drawRect(x_kur, y_top + 2, blok_w, CUBUK_H - 4)

                # Etiket
                tekrar = poz_adet.get((uzunluk, poz), 1)
                p.setPen(QPen(Qt.GlobalColor.white))
                p.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))

                if blok_w > 45:
                    if tekrar > 1 and (uzunluk, poz) not in gosterildi:
                        etiket = f"{poz} ×{tekrar}\n{uzunluk}mm"
                        gosterildi.add((uzunluk, poz))
                    else:
                        etiket = f"{poz}\n{uzunluk}mm"
                    p.drawText(x_kur, y_top + 2, blok_w, CUBUK_H - 4,
                               Qt.AlignmentFlag.AlignCenter, etiket)
                elif blok_w > 28:
                    p.setFont(QFont("Segoe UI", 7))
                    if tekrar > 1 and (uzunluk, poz) not in gosterildi:
                        p.drawText(x_kur, y_top + 2, blok_w, CUBUK_H - 4,
                                   Qt.AlignmentFlag.AlignCenter, f"×{tekrar}")
                        gosterildi.add((uzunluk, poz))
                    else:
                        p.drawText(x_kur, y_top + 2, blok_w, CUBUK_H - 4,
                                   Qt.AlignmentFlag.AlignCenter, str(uzunluk))
                elif blok_w > 14:
                    p.setFont(QFont("Segoe UI", 6))
                    p.drawText(x_kur, y_top + 2, blok_w, CUBUK_H - 4,
                               Qt.AlignmentFlag.AlignCenter, str(poz)[:2])

                x_kur += blok_w + 1

            # Fire bloğu
            fire_w = SOL_PAD + ciz_genislik - x_kur
            if fire_w > 1:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QBrush(QColor("#4a3030")))
                p.drawRect(x_kur, y_top + 2, fire_w, CUBUK_H - 4)
                if fire_w > 32:
                    p.setPen(QPen(QColor("#e08080")))
                    p.setFont(QFont("Segoe UI", 7))
                    p.drawText(x_kur, y_top + 2, fire_w, CUBUK_H - 4,
                               Qt.AlignmentFlag.AlignCenter, f"{cb['fire']}mm")

            # Sağ etiket: verimlilik
            renk_v = RENKLER["accent2"] if cb["verimlilik"] >= 90 else RENKLER["text2"]
            p.setPen(QPen(QColor(renk_v)))
            p.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            p.drawText(SOL_PAD + ciz_genislik + 8, y_top, SAG_PAD, CUBUK_H,
                       Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                       f"%{cb['verimlilik']}")

        # Alt ölçek çizgisi (EN UZUN STOK BOYUNA GÖRE)
        toplam_y = UST_PAD + len(gruplar) * (CUBUK_H + BOSLUK) + 12
        p.setPen(QPen(QColor(RENKLER["border"]), 1))
        p.drawLine(SOL_PAD, toplam_y, SOL_PAD + ciz_genislik, toplam_y)
        p.setFont(QFont("Segoe UI", 7))
        p.setPen(QPen(QColor(RENKLER["text2"])))

        # Cetvel işaretleri (her 1000mm'de veya uygun aralıklarda)
        adim = 1000 if max_stok_boyu >= 3000 else 500
        num_marks = int(max_stok_boyu / adim) + 1

        for i in range(num_marks):
            mm = i * adim
            if mm > max_stok_boyu:
                break
            px = SOL_PAD + round(mm * skala)
            # Dikey işaret
            p.drawLine(px, toplam_y, px, toplam_y + 4)
            # Etiket
            align = Qt.AlignmentFlag.AlignLeft if i == 0 else \
                    Qt.AlignmentFlag.AlignRight if i == num_marks - 1 else \
                    Qt.AlignmentFlag.AlignCenter
            txt = f"{mm}mm" if mm > 0 else "0"
            p.drawText(px - 30, toplam_y + 5, 60, 16, align, txt)

        # Özet
        tc = len(cubuklar)
        ug = len(gruplar)
        p.drawText(SOL_PAD, toplam_y + 22,
                   f"Toplam {tc} çubuk  |  {ug} farklı kombinasyon  |  Cetvel: {max_stok_boyu}mm")

        # QPainter'ı kapat
        p.end()


# ─────────────────────────────────────────────
#  ANA SAYFA
# ─────────────────────────────────────────────
class OptimizasyonPage(QWidget):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app               = app
        self._ctrl             = OptimizasyonController(app.data)
        self._kayit_dizini     = None
        self._build()

    # Controller forward properties
    @property
    def _hafiza(self): return self._ctrl._hafiza
    @property
    def _son_sonuclar(self): return self._ctrl._son_sonuclar
    @_son_sonuclar.setter
    def _son_sonuclar(self, v): self._ctrl._son_sonuclar = v
    @property
    def _son_fire(self): return self._ctrl._son_fire
    @_son_fire.setter
    def _son_fire(self, v): self._ctrl._son_fire = v
    @property
    def _son_min_fire(self): return self._ctrl._son_min_fire
    @_son_min_fire.setter
    def _son_min_fire(self, v): self._ctrl._son_min_fire = v
    @property
    def _son_strateji(self): return self._ctrl._son_strateji
    @_son_strateji.setter
    def _son_strateji(self, v): self._ctrl._son_strateji = v
    @property
    def _stok_guncellendi(self): return self._ctrl._stok_guncellendi
    @_stok_guncellendi.setter
    def _stok_guncellendi(self, v): self._ctrl._stok_guncellendi = v

    # ─────────────────────────────────────────────
    #  ARAYÜZ KURULUM
    # ─────────────────────────────────────────────
    def _build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 22, 28, 8)
        layout.setSpacing(6)

        # ── Başlık + Butonlar
        hdr = QHBoxLayout()
        self._baslik_lbl = QLabel(f"✂️   {tr('opt_baslik')}")
        self._baslik_lbl.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        self._baslik_lbl.setStyleSheet(f"color: {RENKLER['text']};")
        hdr.addWidget(self._baslik_lbl)
        hdr.addStretch()

        self._hdr_btns = []
        for key, cb, color, tip in [
            ("opt_btn_rapor", self.kaydet_birlesik,     RENKLER["accent"],  tr("opt_btn_rapor")),
            ("opt_btn_excel", self.excel_export_btn,    RENKLER["success"], tr("opt_btn_excel")),
            ("opt_btn_pdf",   self.pdf_export_menu_btn, "#e05252",           tr("opt_btn_pdf")),
        ]:
            b = qt_btn(self, tr(key), cb, color)
            b.setToolTip(tip)
            hdr.addWidget(b)
            self._hdr_btns.append((b, key))
        hdr.addWidget(qt_action_btn(self, "temizle", self.hafizayi_temizle,
                                     tooltip=tr("opt_baslik")))

        layout.addLayout(hdr)

        # ── Hafıza etiketi
        self.hafiza_lbl = QLabel(tr("opt_hafiza_bos"))
        self.hafiza_lbl.setStyleSheet(
            f"background: {RENKLER['surface']}; color: {RENKLER['text2']};"
            f" font-size: 9pt; padding: 7px 14px; border-radius: 4px;")
        layout.addWidget(self.hafiza_lbl)

        # ── Ayar paneli
        ayar_frame = QFrame()
        ayar_frame.setStyleSheet(
            f"background-color: {RENKLER['surface']}; border-radius: 4px;")
        ayar = QHBoxLayout(ayar_frame)
        ayar.setContentsMargins(12, 12, 12, 12)
        ayar.setSpacing(12)

        def ayar_group(label, widget):
            grp = QVBoxLayout()
            grp.setSpacing(3)
            lbl = QLabel(label)
            lbl.setStyleSheet(f"color: {RENKLER['text2']}; font-size: 9pt;")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            grp.addWidget(lbl)
            grp.addWidget(widget)
            return grp

        self.profil_cb = QComboBox()
        self.profil_cb.setFixedWidth(140)
        self.profil_cb.currentTextChanged.connect(self._stok_cb_guncelle)
        ayar.addLayout(ayar_group(tr("opt_lbl_profil_cinsi"), self.profil_cb))

        self.stok_cb = QComboBox()
        self.stok_cb.setFixedWidth(100)
        self.stok_cb.setEditable(True)
        ayar.addLayout(ayar_group(tr("opt_lbl_stok_boyu"), self.stok_cb))

        kayitli_fire = str(self.app.data.get("ayarlar", {}).get("fire_payi", 3))
        self.fire_e = QLineEdit(kayitli_fire)
        self.fire_e.setFixedWidth(70)
        self.fire_e.textChanged.connect(self._fire_degisti)
        ayar.addLayout(ayar_group(tr("opt_lbl_fire_payi"), self.fire_e))

        self.min_fire_e = QLineEdit("300")
        self.min_fire_e.setFixedWidth(70)
        ayar.addLayout(ayar_group(tr("opt_lbl_min_fire"), self.min_fire_e))

        self.strateji_cb = QComboBox()
        self.strateji_cb.addItems([
            tr("opt_strateji_buyuk"),
            tr("opt_strateji_kucuk"),
            tr("opt_strateji_eski"),
        ])
        self.strateji_cb.setFixedWidth(200)
        ayar.addLayout(ayar_group(tr("opt_lbl_strateji"), self.strateji_cb))

        opt_btn = qt_btn(ayar_frame, tr("opt_btn_optimize"),
                         self.optimize, RENKLER["accent"])
        opt_btn.setFixedHeight(36)
        ayar.addSpacing(12)
        ayar.addWidget(opt_btn, alignment=Qt.AlignmentFlag.AlignBottom)
        ayar.addStretch()

        layout.addWidget(ayar_frame)

        # ── Özet kartlar
        self.ozet_frame = QFrame()
        self.ozet_frame.setStyleSheet("background: transparent;")
        self.ozet_layout = QHBoxLayout(self.ozet_frame)
        self.ozet_layout.setContentsMargins(0, 0, 0, 0)
        self.ozet_layout.setSpacing(8)
        self.ozet_layout.addStretch()
        layout.addWidget(self.ozet_frame)

        # ── Sekmeler
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet(f"""
            QTabWidget::pane {{
                border: none;
                background-color: {RENKLER['surface']};
            }}
            QTabBar::tab {{
                background: {RENKLER['bg']};
                color: {RENKLER['text2']};
                padding: 6px 16px;
                border: none;
                font-size: 10pt;
                font-family: 'Segoe UI';
            }}
            QTabBar::tab:selected {{
                background: {RENKLER['accent']};
                color: white;
            }}
            QTabBar::tab:hover:!selected {{
                background: {RENKLER['surface2']};
                color: {RENKLER['text']};
            }}
        """)

        # Kesim Planı sekmesi
        self.kesim_text = QTextEdit()
        self.kesim_text.setReadOnly(True)
        self.kesim_text.setFont(QFont("Consolas", 9))
        self.tabs.addTab(self.kesim_text, tr("opt_tab_kesim_plani"))

        # Malzeme Listesi sekmesi
        self.malzeme_text = QTextEdit()
        self.malzeme_text.setReadOnly(True)
        self.malzeme_text.setFont(QFont("Consolas", 9))
        self.tabs.addTab(self.malzeme_text, tr("opt_tab_malzeme"))

        # Operatör Kartı sekmesi
        self.operator_text = QTextEdit()
        self.operator_text.setReadOnly(True)
        self.operator_text.setFont(QFont("Consolas", 9))
        self.tabs.addTab(self.operator_text, tr("opt_tab_operator"))

        # Görsel Plan sekmesi
        self._build_gorsel_sekme()

        layout.addWidget(self.tabs)

    # ─────────────────────────────────────────────
    #  GÖRSEL PLAN SEKMESİ
    # ─────────────────────────────────────────────
    def _build_gorsel_sekme(self):
        gorsel_container = QWidget()
        gorsel_layout    = QVBoxLayout(gorsel_container)
        gorsel_layout.setContentsMargins(0, 0, 0, 0)
        gorsel_layout.setSpacing(4)

        # Araç çubuğu
        ara = QHBoxLayout()
        ara.setContentsMargins(8, 6, 8, 0)
        ara.addWidget(QLabel("Profil:"))
        self._gorsel_profil_cb = QComboBox()
        self._gorsel_profil_cb.setFixedWidth(180)
        self._gorsel_profil_cb.currentTextChanged.connect(self._gorsel_ciz)
        ara.addWidget(self._gorsel_profil_cb)

        self._legend_widget = QWidget()
        self._legend_layout = QHBoxLayout(self._legend_widget)
        self._legend_layout.setContentsMargins(0, 0, 0, 0)
        self._legend_layout.setSpacing(6)
        ara.addWidget(self._legend_widget)
        ara.addStretch()
        gorsel_layout.addLayout(ara)

        # Scroll area + canvas
        self._gorsel_scroll = QScrollArea()
        self._gorsel_scroll.setWidgetResizable(True)
        self._gorsel_scroll.setStyleSheet(
            f"background: {RENKLER['bg']}; border: none;")

        self._gorsel_widget = GorselPlanWidget()
        self._gorsel_scroll.setWidget(self._gorsel_widget)
        gorsel_layout.addWidget(self._gorsel_scroll)

        self.tabs.addTab(gorsel_container, "Görsel Plan")

    def _gorsel_ciz(self):
        profil = self._gorsel_profil_cb.currentText()
        sonuclar = getattr(self, "_gorsel_sonuclar", {})
        self._gorsel_widget.set_data(sonuclar, profil)

        # Legend güncelle
        for i in reversed(range(self._legend_layout.count())):
            w = self._legend_layout.itemAt(i).widget()
            if w:
                w.deleteLater()

        for pz, renk in self._gorsel_widget.poz_renk().items():
            kare = QLabel()
            kare.setFixedSize(14, 14)
            kare.setStyleSheet(f"background-color: {renk}; border-radius: 2px;")
            self._legend_layout.addWidget(kare)
            txt = QLabel(pz)
            txt.setStyleSheet(f"color: {RENKLER['text2']}; font-size: 8pt;")
            self._legend_layout.addWidget(txt)

    def _gorsel_guncelle(self, sonuclar):
        self._gorsel_sonuclar = sonuclar
        profiller = list(sonuclar.keys())
        self._gorsel_profil_cb.blockSignals(True)
        self._gorsel_profil_cb.clear()
        self._gorsel_profil_cb.addItems(profiller)
        self._gorsel_profil_cb.blockSignals(False)
        if profiller:
            self._gorsel_profil_cb.setCurrentIndex(0)
            self._gorsel_ciz()

    # ─────────────────────────────────────────────
    #  YARDIMCI METOTLAR
    # ─────────────────────────────────────────────
    def _fire_degisti(self, val):
        try:
            v = int(val)
            if "ayarlar" not in self.app.data:
                self.app.data["ayarlar"] = {}
            self.app.data["ayarlar"]["fire_payi"] = v
            save_data(self.app.data)
        except Exception:
            pass

    def refresh(self):
        parcalar  = self.app.data["parcalar"]
        profiller = sorted(set(p["cinsi"] for p in parcalar))
        cur = self.profil_cb.currentText()
        self.profil_cb.blockSignals(True)
        self.profil_cb.clear()
        self.profil_cb.addItems([tr("filtre_tumu")] + profiller)
        idx = self.profil_cb.findText(cur)
        self.profil_cb.setCurrentIndex(idx if idx >= 0 else 0)
        self.profil_cb.blockSignals(False)
        self._stok_cb_guncelle()

    def _stok_cb_guncelle(self, *args):
        secili = self.profil_cb.currentText()
        stok   = self.app.data["stok"]
        if secili == tr("filtre_tumu"):
            boylar = sorted(set(str(s["stok_boyu"]) for s in stok))
        else:
            boylar = sorted(set(str(s["stok_boyu"]) for s in stok
                               if s["cinsi"] == secili and s.get("adet", 0) > 0))
        if not boylar:
            boylar = ["6000", "12000"]
        cur = self.stok_cb.currentText()
        self.stok_cb.blockSignals(True)
        self.stok_cb.clear()
        self.stok_cb.addItems(boylar)
        idx = self.stok_cb.findText(cur)
        self.stok_cb.setCurrentIndex(idx if idx >= 0 else 0)
        self.stok_cb.blockSignals(False)

    def _hafiza_lbl_guncelle(self):
        if not self._hafiza:
            self.hafiza_lbl.setText(tr("opt_hafiza_bos"))
            self.hafiza_lbl.setStyleSheet(
                f"background: {RENKLER['surface']}; color: {RENKLER['text2']};"
                f" font-size: 9pt; padding: 7px 14px; border-radius: 4px;")
        else:
            liste = "  |  ".join(self._hafiza.keys())
            self.hafiza_lbl.setText(tr("opt_hafiza_dolu", n=len(self._hafiza), liste=liste))
            self.hafiza_lbl.setStyleSheet(
                f"background: {RENKLER['surface']}; color: {RENKLER['accent2']};"
                f" font-size: 9pt; padding: 7px 14px; border-radius: 4px;")

    def retranslate(self):
        """Dil değiştiğinde tüm UI elemanlarını günceller."""
        # Başlık
        if hasattr(self, "_baslik_lbl"):
            self._baslik_lbl.setText(f"✂️   {tr('opt_baslik')}")
        # Header butonları
        if hasattr(self, "_hdr_btns"):
            for btn, key in self._hdr_btns:
                btn.setText(tr(key))
        # Hafıza etiketi
        if hasattr(self, "hafiza_lbl"):
            self._hafiza_lbl_guncelle()
        # Tab isimleri
        if hasattr(self, "tabs"):
            for i, key in enumerate([
                "opt_tab_kesim_plani", "opt_tab_malzeme",
                "opt_tab_operator", "opt_tab_gorsel"
            ]):
                if i < self.tabs.count():
                    self.tabs.setTabText(i, tr(key))

    def _stok_boylari_dict(self):
        return {p: v["stok_boyu"] for p, v in self._hafiza.items()}

    def _stok_ozeti(self, profil, kalite=None, strateji="buyuk_once"):

        stok_girisleri = [
            s for s in self.app.data.get("stok", [])
            if s["cinsi"] == profil and s.get("adet", 0) > 0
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
                tk_val = _tarih_key(s)
                if sb not in min_tarih or tk_val < min_tarih[sb]:
                    min_tarih[sb] = tk_val
            return sorted(boylar.items(),
                          key=lambda x: min_tarih.get(x[0], (2099, 12, 31)))
        else:
            boylar = defaultdict(int)
            for s in stok_girisleri:
                boylar[s["stok_boyu"]] += s["adet"]
            return sorted(boylar.items(), reverse=(strateji == "buyuk_once"))

    def _ffd_stok(self, parcalar_flat, stok_boy, stok_adet, fire_payi):
        cubuklar = []
        kalan    = []
        for item in parcalar_flat:
            uzunluk = item[0]
            if uzunluk > stok_boy:
                kalan.append(item); continue
            yerlestirildi = False
            for i, (bos, kesimler) in enumerate(cubuklar):
                if bos >= uzunluk + fire_payi:
                    cubuklar[i] = (bos - uzunluk - fire_payi,
                                   kesimler + [item])
                    yerlestirildi = True; break
            if not yerlestirildi:
                if len(cubuklar) < stok_adet:
                    cubuklar.append((stok_boy - uzunluk - fire_payi,
                                     [item]))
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

    def _parca_listesi_duzenle(self, parcalar_flat):
        sayac = defaultdict(int)
        for item in parcalar_flat:
            sayac[item] += 1
        return [(key[0], cnt, key[1], *key[2:]) for key, cnt in sayac.items()]

    def _malzeme_guncelle(self, min_fire=None):
        if not self._hafiza:
            return
        if min_fire is None:
            min_fire = self._son_min_fire
        birlesik = {p: v["sonuc"] for p, v in self._hafiza.items()}
        _, mal_text = rapor_olustur(
            birlesik, self._stok_boylari_dict(), self._son_fire,
            self.app.data["parcalar"], self.app.data.get("proje", {}),
            min_fire=min_fire, stok_data=self.app.data.get("stok", []))
        self.malzeme_text.setPlainText(mal_text)

    def _ozet_kart_guncelle(self, yeni_sonuclar, fire_payi, min_fire):
        # Eski kartları temizle
        while self.ozet_layout.count() > 1:  # son stretch kalsın
            item = self.ozet_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        tc_son   = sum(len(s) for s in yeni_sonuclar.values())
        tf_son   = sum(x["fire"] for s in yeni_sonuclar.values() for x in s)
        verimler = [x["verimlilik"] for s in yeni_sonuclar.values() for x in s]
        ort_v    = round(sum(verimler) / len(verimler), 1) if verimler else 0.0
        tc_haf   = sum(len(v["sonuc"]) for v in self._hafiza.values())

        # Maliyet
        toplam_maliyet = 0.0
        for profil, sonuc in yeni_sonuclar.items():
            for s in sonuc:
                if s.get("kaynak") == "std" and s.get("fiyat_m", 0) > 0:
                    toplam_maliyet += s["stok_boyu"] / 1000 * s["fiyat_m"]
        mal_str  = f"{toplam_maliyet:,.0f} TL" if toplam_maliyet > 0 else "Fiyat gir"
        mal_renk = RENKLER["success"] if toplam_maliyet > 0 else RENKLER["text2"]

        kartlar = [
            (tr("opt_kart_calisma_cubuk"),     str(tc_son),            RENKLER["accent"]),
            (tr("opt_kart_calisma_fire"),      f"{tf_son} mm",         RENKLER["danger"]),
            (tr("opt_kart_ort_verimlilik"),          f"%{ort_v}",            RENKLER["accent2"]),
            (tr("opt_kart_tahmini_maliyet"),         mal_str,                mal_renk),
            (tr("opt_kart_hafiza_profil"),       str(len(self._hafiza)), RENKLER["text"]),
            (tr("opt_kart_hafiza_toplam_cubuk"), str(tc_haf),            RENKLER["accent2"]),
        ]

        for i, (label, val, renk) in enumerate(kartlar):
            card = QFrame()
            card.setStyleSheet(
                f"background: {RENKLER['surface']}; border-radius: 6px;"
                f"border-left: 3px solid {renk};")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(14, 10, 14, 10)

            val_lbl = QLabel(val)
            val_lbl.setFont(QFont("Segoe UI", 15, QFont.Weight.Bold))
            val_lbl.setStyleSheet(f"color: {renk}; background: transparent;")
            val_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            card_layout.addWidget(val_lbl)

            key_lbl = QLabel(label)
            key_lbl.setFont(QFont("Segoe UI", 8))
            key_lbl.setStyleSheet(f"color: {RENKLER['text2']}; background: transparent;")
            key_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            card_layout.addWidget(key_lbl)

            self.ozet_layout.insertWidget(i, card)

    # ─────────────────────────────────────────────
    #  OPTİMİZASYON
    # ─────────────────────────────────────────────
    def optimize(self):
        secili_profil = self.profil_cb.currentText()
        try:
            fire_payi = int(self.fire_e.text())
        except Exception:
            QMessageBox.critical(self, tr("msg_hata"), tr("opt_lbl_fire_payi") + " sayı olmalıdır.")
            return
        try:
            min_fire = int(self.min_fire_e.text())
            if min_fire < 0:
                min_fire = 0
        except Exception:
            min_fire = 0

        # Strateji: ComboBox index bazlı (dil bağımsız)
        strateji_idx = self.strateji_cb.currentIndex()
        if strateji_idx == 1:
            strateji = "kucuk_once"
        elif strateji_idx == 2:
            strateji = "eski_once"
        else:
            strateji = "buyuk_once"

        parcalar  = self.app.data["parcalar"]
        profiller = (sorted(set(p["cinsi"] for p in parcalar))
                     if secili_profil == tr("filtre_tumu") else [secili_profil])
        if not profiller:
            QMessageBox.warning(self, tr("msg_uyari"), tr("msg_parca_listesi_bos"))
            return

        # Uyumsuzluk kontrolü
        ilgili = [p for p in parcalar if p["cinsi"] in profiller]
        kontrol = uyumsuzluk_kontrol(ilgili, self.app.data.get("stok", []))
        if not kontrol["tamam"]:
            dlg = _UyumsuzlukDlg(self, kontrol)
            if dlg.exec() != QDialog.DialogCode.Accepted:
                return

        # Plan oluştur
        plan = {}
        for profil in profiller:
            pp = [p for p in parcalar if p["cinsi"] == profil]
            if not pp:
                continue
            kaliteler = sorted(set(p.get("kalite", "S235JR") for p in pp))
            grp = {}
            for kal in kaliteler:
                plist = [(p["uzunluk"], p["adet"], p["poz"], p.get("aciklama", ""))
                         for p in pp if p.get("kalite", "S235JR") == kal]
                stok  = self._stok_ozeti(profil, kal, strateji=strateji)
                grp[kal] = {"plist": plist, "stok": stok}
            plan[profil] = grp

        if not plan:
            QMessageBox.warning(self, tr("msg_uyari"), tr("msg_parca_listesi_bos"))
            return

        # Onay dialogu
        secimler = _OnayDlg(self, plan, fire_payi, self._son_strateji).exec_get()
        if secimler is None:
            return

        # ── Stok boyundan uzun parçaları tespit et — bölme öner
        # Her profil/kalite için: hem stok boylarının hem std_boy'un maksimumu eşiktir
        uzun_parcalar = []
        profil_max_boy = {}  # (profil, kalite) → max_boy

        for profil, kal_secimler in secimler.items():
            for kalite, secim in kal_secimler.items():
                stok_list = secim.get("stok_list", [])
                std_boy   = secim.get("std_boy")  # None = sadece stokla sınırla
                # Eşik: stok boylarının ve std_boy'un maksimumu
                kandidatlar = [sb for sb, _ in stok_list]
                if std_boy:
                    kandidatlar.append(std_boy)
                max_boy = max(kandidatlar) if kandidatlar else 6000
                profil_max_boy[(profil, kalite)] = max_boy

                plist = plan.get(profil, {}).get(kalite, {}).get("plist", [])
                for item in plist:
                    uzunluk = item[0]
                    adet    = item[1]
                    poz     = item[2]
                    if uzunluk > max_boy:
                        uzun_parcalar.append((profil, kalite, poz, uzunluk, adet))

        if uzun_parcalar:
            # Her parça için kendi max_boy'unu bölme dialoguna ilet
            # Dialog tek bir ref_boy bekliyor — her parçanın kendi eşiğini göster
            # Bunun için en yaygın (mod) max_boy'u referans al
            from collections import Counter
            ref_boy = Counter(
                profil_max_boy.get((p, k), 6000)
                for p, k, *_ in uzun_parcalar
            ).most_common(1)[0][0]

            # uzun_parcalar'a max_boy bilgisini de ekle
            uzun_parcalar_detay = [
                (p, k, poz, uz, ad, profil_max_boy.get((p, k), ref_boy))
                for p, k, poz, uz, ad in uzun_parcalar
            ]
            bolme_dlg = _BolmeOneriDlg(self, self.app.data,
                                        uzun_parcalar_detay, ref_boy)
            bolme_dlg.exec()
            if bolme_dlg.uygulandi_mi():
                # Parça listesi değişti — plan + secimler yeniden oluştur
                parcalar = self.app.data["parcalar"]
                plan = {}
                for profil in profiller:
                    pp = [p for p in parcalar if p["cinsi"] == profil]
                    if not pp:
                        continue
                    kaliteler = sorted(set(p.get("kalite", "S235JR") for p in pp))
                    grp = {}
                    for kal in kaliteler:
                        plist = [(p["uzunluk"], p["adet"], p["poz"], p.get("aciklama", ""))
                                 for p in pp if p.get("kalite", "S235JR") == kal]
                        stok  = self._stok_ozeti(profil, kal, strateji=strateji)
                        grp[kal] = {"plist": plist, "stok": stok}
                    plan[profil] = grp
                # secimler'deki plist referanslarını güncelle
                for profil, kal_sec in secimler.items():
                    for kal in kal_sec:
                        if profil in plan and kal in plan[profil]:
                            kal_sec[kal]["_plist_guncellendi"] = True
                if "parcalar" in self.app.frames:
                    self.app.frames["parcalar"].refresh()
            else:
                return  # İptal — optimize durdu

        # Optimizasyon — Worker thread + yükleme ekranı
        profil_kalite_sayisi = sum(len(ks) for ks in secimler.values())
        worker = _OptimizasyonWorker(
            secimler, plan, fire_payi, profiller,
            self._ffd_stok, self._parca_listesi_duzenle)
        yukleme = _YuklemeEkrani(self, worker, profil_kalite_sayisi)
        yeni_sonuclar, hata_msg = yukleme.exec_optimize()

        if hata_msg:
            QMessageBox.critical(self, tr("msg_hata"), hata_msg)
            return
        if not yeni_sonuclar:
            QMessageBox.warning(self, tr("msg_uyari"), tr("msg_hic_profil_optimize_edilemedi"))
            return

        # Hafızaya kaydet
        for profil, sonuc in yeni_sonuclar.items():
            sb = sonuc[0].get("stok_boyu", 6000) if sonuc else 6000
            self._hafiza[profil] = {
                "sonuc": sonuc, "stok_boyu": sb,
                "fire_payi": fire_payi, "min_fire": min_fire
            }

        self._son_sonuclar     = yeni_sonuclar
        self._son_fire         = fire_payi
        self._son_min_fire     = min_fire
        self._son_strateji     = strateji
        self._stok_guncellendi = False
        self._hafiza_lbl_guncelle()

        # Özet kartlar
        self._ozet_kart_guncelle(yeni_sonuclar, fire_payi, min_fire)

        # Raporlar
        proje = self.app.data.get("proje", {})
        parcalar = self.app.data["parcalar"]
        stok_data = self.app.data.get("stok", [])
        kesim_parcalari = []
        for profil, sonuc in yeni_sonuclar.items():
            plist = [p for p in parcalar if p.get("cinsi") == profil]
            kesim_parcalari.append(
                kesim_raporu_profil(profil, sonuc, plist, stok_data,
                                    fire_payi, proje, min_fire=min_fire))
        kesim_text = ("\n" + "=" * 77 + "\n").join(kesim_parcalari)

        sb_dict = {p: s[0].get("stok_boyu", 6000) for p, s in yeni_sonuclar.items()}
        op_text = operator_karti_olustur(
            yeni_sonuclar, sb_dict, fire_payi,
            self.app.data["parcalar"], self.app.data.get("proje", {}),
            min_fire=min_fire)

        self.kesim_text.setPlainText(kesim_text)
        self.operator_text.setPlainText(op_text)
        self._malzeme_guncelle(min_fire=min_fire)
        self._gorsel_guncelle(yeni_sonuclar)

        # Sonuçları app.data'ya kaydet
        self.app.data["son_sonuclar"] = yeni_sonuclar

        # Dashboard'ı güncelle (sinyal gönder)
        signals = get_signals()
        signals.optimizasyon_tamamlandi.emit(yeni_sonuclar)

        log.info(f"Optimizasyon: {len(yeni_sonuclar)} profil, "
                 f"{sum(len(v) for v in yeni_sonuclar.values())} cubuk")
        cubuk_sayisi = sum(len(v) for v in yeni_sonuclar.values())
        toast(self, tr("opt_baslik") + f" ✓ — {cubuk_sayisi} bar", "success")

    # ─────────────────────────────────────────────
    #  HAFIZA TEMİZLE
    # ─────────────────────────────────────────────
    def hafizayi_temizle(self):
        if not self._hafiza:
            QMessageBox.information(self, tr("msg_bilgi"), tr("msg_stok_bos"))
            return
        profil_liste = "\n".join(f"  \u2022 {p}" for p in self._hafiza)
        if QMessageBox.question(self, tr("msg_onay"),
                f"{len(self._hafiza)} {tr('opt_lbl_profil_cinsi')} silinsin mi?\n\n{profil_liste}"
                ) != QMessageBox.StandardButton.Yes:
            return
        self._hafiza.clear()
        self._son_sonuclar = {}
        self.app.data["son_sonuclar"] = {}
        self._hafiza_lbl_guncelle()

        # Dashboard'ı güncelle (sinyal gönder)
        signals = get_signals()
        signals.optimizasyon_tamamlandi.emit({})
        while self.ozet_layout.count() > 1:
            item = self.ozet_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.kesim_text.clear()
        self.malzeme_text.clear()
        self.operator_text.clear()
        self._gorsel_guncelle({})

    # ─────────────────────────────────────────────
    #  STOK GÜNCELLEME
    # ─────────────────────────────────────────────
    def _stok_guncelle_kayit_sonrasi(self):
        if self._stok_guncellendi or not self._hafiza:
            return
        proje_ismi = self.app.data.get("proje", {}).get("proje_ismi", tr("proje_varsayilan_isim")) or tr("proje_varsayilan_isim")
        not_metni  = tr("stok_kullanildi_proje_notu", proje_ismi=proje_ismi)
        stok       = self.app.data["stok"]
        degisiklik = False

        for profil, hv in self._hafiza.items():
            kullanilan = len(hv.get("sonuc", []))
            sb         = hv.get("stok_boyu", 6000)
            uygun      = [(i, s) for i, s in enumerate(stok)
                          if s["cinsi"] == profil and s["stok_boyu"] == sb]
            if not uygun:
                continue
            kalan = kullanilan
            for idx, kayit in uygun:
                if kalan <= 0: break
                mevcut         = kayit.get("adet", 0)
                dusulen        = min(mevcut, kalan)
                stok[idx]["adet"] = mevcut - dusulen
                kalan         -= dusulen
                mn             = stok[idx].get("notlar", "")
                if not_metni not in mn:
                    stok[idx]["notlar"] = (
                        mn + ("  |  " if mn else "") + not_metni).strip()
                degisiklik = True

        if degisiklik:
            sync_stok(self.app.data)
            if "stok" in self.app.frames:
                self.app.frames["stok"].refresh()
            self._stok_guncellendi = True
            sifir = [s["cinsi"] for s in stok if s.get("adet", 0) <= 0]
            mesaj = (tr("stok_guncellendi_kullanilan_cubuklar_dusuldu") + "\n"
                     + tr("stok_proje_notu", not_metni=not_metni))
            if sifir:
                mesaj += "\n\n⚠  " + tr("stok_adedi_sifir_dusen_profiller") + "\n" + \
                         "\n".join(f"  • {p}" for p in set(sifir))
            QMessageBox.information(self, tr("stok_guncellendi_baslik"), mesaj)

    # ─────────────────────────────────────────────
    #  KAYIT METOTLARI
    # ─────────────────────────────────────────────
    def _proje_klasoru(self):
        proje      = self.app.data.get("proje", {})
        proje_ismi = proje.get("proje_ismi", tr("proje_varsayilan_isim")) or tr("proje_varsayilan_isim")
        guvenli    = "".join(c for c in proje_ismi
                             if c not in r'\/:*?"<>|').strip() or tr("proje_varsayilan_isim")
        if not self._kayit_dizini:
            secilen = QFileDialog.getExistingDirectory(
                self, tr("opt_btn_rapor_kaydet_baslik"))
            if not secilen:
                return None
            self._kayit_dizini = secilen
        klasor = os.path.join(self._kayit_dizini, guvenli)
        try:
            os.makedirs(klasor, exist_ok=True)
        except PermissionError:
            QMessageBox.warning(
                self, tr("msg_uyari"),
                tr("msg_yazma_izni_yok").format(dizin=self._kayit_dizini)
            )
            self._kayit_dizini = None
            return None
        return klasor

    def kaydet_birlesik(self):
        if not self._son_sonuclar:
            QMessageBox.warning(self, tr("msg_uyari"), tr("opt_baslik") + " ilk.")
            return
        klasor = self._proje_klasoru()
        if not klasor: return
        try:
            proje  = self.app.data.get("proje", {})
            tarih  = datetime.now().strftime("%Y%m%d_%H%M")
            kaydedilenler = []
            for profil, sonuc in self._son_sonuclar.items():
                plist  = [p for p in self.app.data.get("parcalar", [])
                          if p.get("cinsi") == profil]
                icerik = birlesik_rapor_profil(
                    profil, sonuc, plist,
                    self.app.data.get("stok", []),
                    self._son_fire, proje,
                    min_fire=self._son_min_fire)
                gp    = "".join(c for c in profil if c not in r'\/:*?"<>|').strip()
                dosya = os.path.join(klasor, f"{gp}_rapor_{tarih}.txt")
                with open(dosya, "w", encoding="utf-8") as f:
                    f.write(icerik)
                kaydedilenler.append(os.path.basename(dosya))
            QMessageBox.information(self, tr("msg_basarili"),
                f"{len(kaydedilenler)} {tr('opt_tab_kesim_plani')} raporu kaydedildi:\n\n" +
                "\n".join(f"  \u2022 {d}" for d in kaydedilenler) +
                f"\n\n: {klasor}")
            self._stok_guncelle_kayit_sonrasi()
            toast(self, tr("opt_btn_rapor") + " ✓", "success")
        except OSError as e:
            QMessageBox.critical(self, tr("msg_hata"), f"{tr('msg_dosya_yazma_hatasi')}:\n{e}")
            toast(self, tr("opt_btn_rapor") + " ✗", "error")
        except Exception as e:
            log.error(f"kaydet_birlesik: {e}")
            QMessageBox.critical(self, tr("msg_hata"), str(e))

    def excel_export_btn(self):
        if not check_feature(self, self.app, "excel_export"):
            return
        if not self._hafiza:
            QMessageBox.warning(self, tr("msg_uyari"), tr("msg_basarili") + " — " + tr("opt_baslik") + " first")
            return
        klasor = self._proje_klasoru()
        if not klasor: return
        proje      = self.app.data.get("proje", {})
        proje_ismi = proje.get("proje_ismi", tr("proje_varsayilan_isim")) or tr("proje_varsayilan_isim")
        guvenli    = "".join(c for c in proje_ismi
                             if c not in r'\/:*?"<>|').strip() or tr("proje_varsayilan_isim")
        tarih      = datetime.now().strftime("%Y%m%d_%H%M")
        dosya_yolu = os.path.join(klasor, f"{guvenli}_rapor_{tarih}.xlsx")
        birlesik   = {p: v["sonuc"] for p, v in self._hafiza.items()}
        sb_dict    = self._stok_boylari_dict()
        try:
            excel_export(birlesik, sb_dict, self._son_fire,
                         self.app.data["parcalar"], dosya_yolu, proje,
                         stok_data=self.app.data.get("stok", []))
            QMessageBox.information(self, tr("msg_basarili"),
                f"{tr('opt_btn_excel')} ({len(self._hafiza)} {tr('opt_lbl_profil_cinsi')}):\n{dosya_yolu}")
            self._stok_guncelle_kayit_sonrasi()
        except Exception as e:
            QMessageBox.critical(self, tr("msg_hata"), f"Excel:\n{e}")

    def pdf_export_menu_btn(self):
        """PDF export seçenekleri menüsünü gösterir."""
        if not check_feature(self, self.app, "pdf_export"):
            return
        if not self._hafiza:
            QMessageBox.warning(self, tr("msg_uyari"), tr("opt_baslik") + " ilk.")
            return

        # PDF türü seçim dialogu
        dlg = QPDFExportDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            secim = dlg.secim()
            if secim == "kesim_karti":
                self.pdf_kesim_karti_kaydet()
            elif secim == "malzeme":
                self.pdf_malzeme_listesi_kaydet()
            elif secim == "gorsel":
                self.pdf_gorsel_plan_kaydet()
            elif secim == "tumunu":
                self.pdf_tumunu_kaydet()

    def pdf_kesim_karti_kaydet(self):
        """Operatör kesim kartı PDF'i oluşturur."""
        klasor = self._proje_klasoru()
        if not klasor:
            return

        proje = self.app.data.get("proje", {})
        proje_ismi = proje.get("proje_ismi", tr("proje_varsayilan_isim")) or tr("proje_varsayilan_isim")
        guvenli = "".join(c for c in proje_ismi if c not in r'\/:*?"<>|').strip() or tr("proje_varsayilan_isim")
        tarih = datetime.now().strftime("%Y%m%d_%H%M")
        dosya_yolu = os.path.join(klasor, f"{guvenli}_kesim_karti_{tarih}.pdf")

        birlesik = {p: v["sonuc"] for p, v in self._hafiza.items()}
        sb_dict = self._stok_boylari_dict()

        try:
            basarili = pdf_kesim_karti_olustur(
                birlesik, sb_dict, self._son_fire,
                self.app.data["parcalar"], proje, dosya_yolu,
                min_fire=self._son_min_fire
            )
            if basarili:
                QMessageBox.information(self, tr("msg_basarili"),
                    f"{tr('opt_btn_pdf')} ({tr('opt_tab_kesim_plani')}):\n{dosya_yolu}")
                toast(self, f"✅ {tr('opt_tab_kesim_plani')} PDF", "success")
            else:
                QMessageBox.warning(self, tr("msg_hata"), tr("msg_pdf_olusturulamadi"))
        except Exception as e:
            QMessageBox.critical(self, tr("msg_hata"), f"PDF:\n{e}")

    def pdf_malzeme_listesi_kaydet(self):
        """Malzeme listesi PDF'i oluşturur."""
        klasor = self._proje_klasoru()
        if not klasor:
            return

        proje = self.app.data.get("proje", {})
        proje_ismi = proje.get("proje_ismi", tr("proje_varsayilan_isim")) or tr("proje_varsayilan_isim")
        guvenli = "".join(c for c in proje_ismi if c not in r'\/:*?"<>|').strip() or tr("proje_varsayilan_isim")
        tarih = datetime.now().strftime("%Y%m%d_%H%M")
        dosya_yolu = os.path.join(klasor, f"{guvenli}_malzeme_listesi_{tarih}.pdf")

        birlesik = {p: v["sonuc"] for p, v in self._hafiza.items()}
        sb_dict = self._stok_boylari_dict()

        try:
            basarili = pdf_malzeme_listesi_olustur(
                birlesik, sb_dict,
                self.app.data["parcalar"],
                self.app.data.get("stok", []),
                proje, dosya_yolu
            )
            if basarili:
                QMessageBox.information(self, tr("msg_basarili"),
                    f"{tr('opt_btn_pdf')} ({tr('opt_tab_malzeme')}):\n{dosya_yolu}")
                toast(self, f"✅ {tr('opt_tab_malzeme')} PDF", "success")
            else:
                QMessageBox.warning(self, tr("msg_hata"), tr("msg_pdf_olusturulamadi"))
        except Exception as e:
            QMessageBox.critical(self, tr("msg_hata"), f"PDF:\n{e}")

    def pdf_gorsel_plan_kaydet(self):
        """Görsel kesim planı PDF'i oluşturur."""
        klasor = self._proje_klasoru()
        if not klasor:
            return

        proje = self.app.data.get("proje", {})
        proje_ismi = proje.get("proje_ismi", tr("proje_varsayilan_isim")) or tr("proje_varsayilan_isim")
        guvenli = "".join(c for c in proje_ismi if c not in r'\/:*?"<>|').strip() or tr("proje_varsayilan_isim")
        tarih = datetime.now().strftime("%Y%m%d_%H%M")

        birlesik = {p: v["sonuc"] for p, v in self._hafiza.items()}
        sb_dict = self._stok_boylari_dict()

        # Tüm profiller için ayrı PDF'ler oluştur
        basarili_sayisi = 0
        try:
            for profil, sonuc in birlesik.items():
                prof_guvenli = "".join(c for c in profil if c not in r'\/:*?"<>|').strip()
                dosya_yolu = os.path.join(klasor, f"{guvenli}_gorsel_{prof_guvenli}_{tarih}.pdf")

                basarili = pdf_gorsel_kesim_plani(
                    profil, sonuc, sb_dict.get(profil, 6000),
                    proje, dosya_yolu
                )
                if basarili:
                    basarili_sayisi += 1

            if basarili_sayisi > 0:
                QMessageBox.information(self, tr("msg_basarili"),
                    f"{basarili_sayisi} {tr('opt_tab_gorsel')} PDF:\n{klasor}")
                toast(self, f"✅ {basarili_sayisi} {tr('opt_tab_gorsel')} PDF", "success")
            else:
                QMessageBox.warning(self, tr("msg_hata"), tr("msg_pdf_olusturulamadi"))
        except Exception as e:
            QMessageBox.critical(self, tr("msg_hata"), f"PDF:\n{e}")

    def pdf_tumunu_kaydet(self):
        """Tüm PDF raporlarını (kesim kartı + malzeme + görsel) oluşturur."""
        klasor = self._proje_klasoru()
        if not klasor:
            return

        basarili_liste = []

        # 1. Kesim Kartı
        try:
            proje = self.app.data.get("proje", {})
            proje_ismi = proje.get("proje_ismi", tr("proje_varsayilan_isim")) or tr("proje_varsayilan_isim")
            guvenli = "".join(c for c in proje_ismi if c not in r'\/:*?"<>|').strip() or tr("proje_varsayilan_isim")
            tarih = datetime.now().strftime("%Y%m%d_%H%M")
            dosya = os.path.join(klasor, f"{guvenli}_kesim_karti_{tarih}.pdf")

            birlesik = {p: v["sonuc"] for p, v in self._hafiza.items()}
            sb_dict = self._stok_boylari_dict()

            if pdf_kesim_karti_olustur(birlesik, sb_dict, self._son_fire,
                                       self.app.data["parcalar"], proje, dosya,
                                       min_fire=self._son_min_fire):
                basarili_liste.append(tr("msg_pdf_kesim_karti"))
        except Exception as e:
            log.error(f"{tr('msg_pdf_kesim_karti_hatasi')}: {e}")

        # 2. Malzeme Listesi
        try:
            dosya = os.path.join(klasor, f"{guvenli}_malzeme_listesi_{tarih}.pdf")
            if pdf_malzeme_listesi_olustur(birlesik, sb_dict,
                                           self.app.data["parcalar"],
                                           self.app.data.get("stok", []),
                                           proje, dosya):
                basarili_liste.append(tr("msg_pdf_malzeme_listesi"))
        except Exception as e:
            log.error(f"{tr('msg_pdf_malzeme_listesi_hatasi')}: {e}")

        # 3. Görsel Planlar
        gorsel_sayisi = 0
        try:
            for profil, sonuc in birlesik.items():
                prof_guvenli = "".join(c for c in profil if c not in r'\/:*?"<>|').strip()
                dosya = os.path.join(klasor, f"{guvenli}_gorsel_{prof_guvenli}_{tarih}.pdf")
                if pdf_gorsel_kesim_plani(profil, sonuc, sb_dict.get(profil, 6000),
                                         proje, dosya):
                    gorsel_sayisi += 1
            if gorsel_sayisi > 0:
                basarili_liste.append(tr("msg_pdf_gorsel_planlar", count=gorsel_sayisi))
        except Exception as e:
            log.error(f"{tr('msg_pdf_gorsel_plan_hatasi')}: {e}")

        # Sonuç
        if basarili_liste:
            mesaj = tr("opt_btn_pdf") + " — " + ", ".join(basarili_liste)
            mesaj += f"\n\n{klasor}"
            QMessageBox.information(self, tr("msg_basarili"), mesaj)
            toast(self, f"✅ {len(basarili_liste)} PDF", "success")
            self._stok_guncelle_kayit_sonrasi()
        else:
            QMessageBox.warning(self, tr("msg_hata"), tr("msg_pdf_olusturulamadi"))


# ─────────────────────────────────────────────
#  OPTİMİZASYON WORKER (ayrı thread)
# ─────────────────────────────────────────────
class _OptimizasyonWorker(QThread):
    """
    Optimizasyon hesaplamasını ana UI thread'inden ayırır.
    Sinyaller aracılığıyla ilerleme ve sonuç bildirir.
    """
    ilerleme   = Signal(str, int)   # (profil_adi, yuzde_0_100)
    tamamlandi = Signal(dict)       # sonuc_dict
    hata       = Signal(str)        # hata_mesaji

    def __init__(self, secimler, plan, fire_payi, profiller,
                 ffd_stok_fn, parca_duzenle_fn):
        super().__init__()
        self._secimler        = secimler
        self._plan            = plan
        self._fire_payi       = fire_payi
        self._profiller       = profiller
        self._ffd_stok        = ffd_stok_fn
        self._parca_duzenle   = parca_duzenle_fn

    def run(self):
        from backend.algoritma import optimize_kesim
        yeni_sonuclar = {}
        toplam = sum(len(ks) for ks in self._secimler.values())
        tamamlanan = 0

        for profil, kal_secimler in self._secimler.items():
            sonuc_cubuklar = []
            for kalite, secim in kal_secimler.items():
                plist     = self._plan.get(profil, {}).get(kalite, {}).get("plist", [])
                stok_list = secim["stok_list"]
                std_boy   = secim["std_boy"]

                parcalar_flat = sorted(
                    [(u, pz, ac) if ac else (u, pz) for u, a, pz, ac in plist for _ in range(a)],
                    key=lambda x: -x[0])
                kalan = parcalar_flat

                for stok_boy, stok_adet in stok_list:
                    if not kalan:
                        break
                    res, kalan = self._ffd_stok(kalan, stok_boy,
                                                stok_adet, self._fire_payi)
                    for s in res:
                        s["cubuk_no"] = len(sonuc_cubuklar) + s["cubuk_no"]
                        s["kalite"]   = kalite
                    sonuc_cubuklar.extend(res)

                if kalan:
                    if std_boy is None:
                        self.hata.emit(
                            f"[{profil}/{kalite}] {tr('msg_stok_yetmedi_std_boy_secilmedi')}")
                        return
                    try:
                        std_sonuc = optimize_kesim(
                            self._parca_duzenle(kalan), std_boy,
                            self._fire_payi)
                        fiyat_m = secim.get("fiyat_m", 0.0)
                        for s in std_sonuc:
                            s["stok_boyu"] = std_boy
                            s["kalite"]    = kalite
                            s["cubuk_no"]  = len(sonuc_cubuklar) + s["cubuk_no"]
                            s["kaynak"]    = "std"
                            s["fiyat_m"]   = fiyat_m
                        sonuc_cubuklar.extend(std_sonuc)
                    except ValueError as e:
                        self.hata.emit(str(e))
                        return

                tamamlanan += 1
                yuzde = int(tamamlanan / toplam * 100)
                self.ilerleme.emit(profil, yuzde)

            if sonuc_cubuklar:
                yeni_sonuclar[profil] = sonuc_cubuklar

        if not yeni_sonuclar:
            self.hata.emit(tr("msg_hic_profil_optimize_edilemedi"))
            return

        self.tamamlandi.emit(yeni_sonuclar)


# ─────────────────────────────────────────────
#  YÜKLEME EKRANI (modal loading dialog)
# ─────────────────────────────────────────────
class _YuklemeEkrani(QDialog):
    """
    Optimizasyon devam ederken gösterilen modal ilerleme penceresi.
    Worker thread'i içeride çalıştırır; UI thread'i donmaz.
    """
    def __init__(self, parent, worker: "_OptimizasyonWorker", profil_sayisi: int):
        super().__init__(parent)
        self.setWindowTitle(tr("opt_baslik"))
        self.setModal(True)
        self.setFixedSize(420, 220)
        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.CustomizeWindowHint |
            Qt.WindowType.WindowTitleHint)
        self.setStyleSheet(f"background: {RENKLER['bg']};")

        self._worker     = worker
        self._sonuclar   = None
        self._hata_mesaj = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 28, 32, 24)
        layout.setSpacing(14)

        # İkon + başlık
        baslik = QLabel(f"⚙  {tr('opt_baslik')}")
        baslik.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        baslik.setStyleSheet(f"color: {RENKLER['accent2']};")
        baslik.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(baslik)

        # Profil etiketi
        self._profil_lbl = QLabel(tr("yukleme_basliyor"))
        self._profil_lbl.setStyleSheet(
            f"color: {RENKLER['text2']}; font-size: 9pt;")
        self._profil_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._profil_lbl)

        # Progress bar
        self._bar = QProgressBar()
        self._bar.setRange(0, 100)
        self._bar.setValue(0)
        self._bar.setFixedHeight(18)
        self._bar.setTextVisible(True)
        self._bar.setStyleSheet(f"""
            QProgressBar {{
                background: {RENKLER['surface2']};
                border: 1px solid {RENKLER['border']};
                border-radius: 9px;
                text-align: center;
                color: {RENKLER['text']};
                font-size: 9pt;
            }}
            QProgressBar::chunk {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 {RENKLER['accent']}, stop:1 {RENKLER['accent2']});
                border-radius: 9px;
            }}
        """)
        layout.addWidget(self._bar)

        # Alt bilgi
        self._bilgi_lbl = QLabel(tr("yukleme_toplam_profil_isleniyor", count=profil_sayisi))
        self._bilgi_lbl.setStyleSheet(
            f"color: {RENKLER['text2']}; font-size: 8pt; font-style: italic;")
        self._bilgi_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._bilgi_lbl)

        layout.addStretch()

        # Sinyalleri bağla
        worker.ilerleme.connect(self._guncelle)
        worker.tamamlandi.connect(self._bitti)
        worker.hata.connect(self._hata)

    def _guncelle(self, profil: str, yuzde: int):
        self._profil_lbl.setText(tr("yukleme_isleniyor", profil=profil))
        self._bar.setValue(yuzde)

    def _bitti(self, sonuclar: dict):
        self._sonuclar = sonuclar
        self._bar.setValue(100)
        self._profil_lbl.setText(tr("yukleme_tamamlandi"))
        # Kısa gecikme ile kapat — kullanıcı "tamamlandı" görsün
        QTimer.singleShot(400, self.accept)

    def _hata(self, mesaj: str):
        self._hata_mesaj = mesaj
        self.reject()

    def exec_optimize(self) -> tuple[dict | None, str | None]:
        """Worker'ı başlat, dialog'u göster. (sonuclar, hata) döner."""
        self._worker.start()
        self.exec()
        return self._sonuclar, self._hata_mesaj

# ─────────────────────────────────────────────
#  BÖLME ÖNERİ DİALOGU
# ─────────────────────────────────────────────
class _BolmeOneriDlg(QDialog):
    """
    Seçilen stok boyundan uzun parçaları tespit eder,
    ikiye bölme önerir ve kullanıcı onayıyla parça listesini günceller.

    Döner (exec): Accepted → bölme uygulandı, Rejected → iptal/atla
    """

    def __init__(self, parent, app_data: dict, uzun_parcalar: list, std_boy: int):
        """
        uzun_parcalar: [(profil, kalite, poz, uzunluk, adet, max_boy), ...]
                       max_boy opsiyonel — yoksa std_boy kullanılır
        std_boy      : referans boy (başlık mesajında gösterilir)
        """
        super().__init__(parent)
        self._data         = app_data
        # 5 elemanlı eski format da destekle — max_boy yoksa std_boy kullan
        self._uzun = []
        for item in uzun_parcalar:
            if len(item) == 6:
                self._uzun.append(item)
            else:
                cinsi, kalite, poz, uzunluk, adet = item
                self._uzun.append((cinsi, kalite, poz, uzunluk, adet, std_boy))
        self._std_boy      = std_boy
        self._bolme_secim  = {}
        self._uygulandi    = False

        self.setWindowTitle(tr("dlg_bolme_oneri_baslik"))
        self.setMinimumWidth(580)
        self.setMaximumHeight(680)
        self.setStyleSheet(f"background: {RENKLER['bg']};")
        self._build()

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 18, 24, 12)
        layout.setSpacing(10)

        # Başlık
        baslik = QLabel("⚠  " + tr("dlg_bolme_oneri_baslik_uyari"))
        baslik.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        baslik.setStyleSheet(f"color: {RENKLER['orange']};")
        layout.addWidget(baslik)

        aciklama = QLabel(
            tr("dlg_bolme_oneri_aciklama", std_boy=self._std_boy))
        aciklama.setStyleSheet(f"color: {RENKLER['text2']}; font-size: 9pt;")
        aciklama.setWordWrap(True)
        layout.addWidget(aciklama)

        # Scroll area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(f"background: {RENKLER['bg']}; border: none;")
        inner  = QWidget()
        inner.setStyleSheet(f"background: {RENKLER['bg']};")
        inner_layout = QVBoxLayout(inner)
        inner_layout.setContentsMargins(0, 0, 0, 0)
        inner_layout.setSpacing(8)

        self._satirlar = []

        for cinsi, kalite, poz, uzunluk, adet, max_boy in self._uzun:
            # Önerilen bölme: eşit böl, her parça max_boy'dan küçük olmalı
            onerilen = uzunluk // 2
            while onerilen > max_boy - 10:
                onerilen = onerilen // 2

            kutu = QGroupBox(
                tr("dlg_bolme_oneri_parca_ozet", poz=poz, cinsi=cinsi, uzunluk=uzunluk, adet=adet, max_boy=max_boy))
            kutu.setStyleSheet(f"""
                QGroupBox {{
                    background: {RENKLER['surface']};
                    border: 1px solid {RENKLER['orange']};
                    border-radius: 6px;
                    margin-top: 8px;
                    font-size: 10pt;
                    font-weight: bold;
                    color: {RENKLER['orange']};
                    padding: 8px;
                }}
                QGroupBox::title {{
                    subcontrol-origin: margin;
                    left: 10px; padding: 0 4px;
                }}
            """)
            kutu_layout = QVBoxLayout(kutu)
            kutu_layout.setSpacing(6)

            # Mevcut / önerilen satırı
            bilgi_row = QHBoxLayout()
            mevcut_lbl = QLabel(tr("dlg_bolme_oneri_mevcut", uzunluk=uzunluk))
            mevcut_lbl.setStyleSheet(f"color: {RENKLER['danger']}; font-size: 9pt; font-weight: bold;")
            bilgi_row.addWidget(mevcut_lbl)
            ok_lbl = QLabel(tr("dlg_bolme_oneri_ikiye_bolunecek"))
            ok_lbl.setStyleSheet(f"color: {RENKLER['text2']}; font-size: 9pt;")
            bilgi_row.addWidget(ok_lbl)
            bilgi_row.addStretch()
            kutu_layout.addLayout(bilgi_row)

            # İki ayrı giriş satırı
            giris_grid = QGridLayout()
            giris_grid.setSpacing(8)

            def _stil_normal():
                return (f"background:{RENKLER['surface2']}; color:{RENKLER['text']};"
                        f"border:1px solid {RENKLER['border']}; border-radius:4px;"
                        f"padding:4px 8px; font-size:10pt; font-weight:bold;")

            def _stil_hata():
                return (f"background:#2a0e0e; color:{RENKLER['danger']};"
                        f"border:1px solid {RENKLER['danger']}; border-radius:4px;"
                        f"padding:4px 8px; font-size:10pt; font-weight:bold;")

            def _stil_tamam():
                return (f"background:#062018; color:{RENKLER['success']};"
                        f"border:1px solid {RENKLER['success']}; border-radius:4px;"
                        f"padding:4px 8px; font-size:10pt; font-weight:bold;")

            # Parça 1
            p1_lbl = QLabel(tr("dlg_bolme_oneri_parca1_uzunluk"))
            p1_lbl.setStyleSheet(f"color:{RENKLER['text']}; font-size:10pt; font-weight:bold;")
            giris_grid.addWidget(p1_lbl, 0, 0)
            e1 = QLineEdit(str(onerilen))
            e1.setFixedWidth(120)
            e1.setPlaceholderText(tr("birim_mm"))
            e1.setStyleSheet(_stil_normal())
            giris_grid.addWidget(e1, 0, 1)

            # Part 2
            p2_lbl = QLabel(tr("dlg_bolme_oneri_parca2_uzunluk"))
            p2_lbl.setStyleSheet(f"color:{RENKLER['text']}; font-size:10pt; font-weight:bold;")
            giris_grid.addWidget(p2_lbl, 1, 0)
            e2 = QLineEdit(str(uzunluk - onerilen))
            e2.setFixedWidth(120)
            e2.setPlaceholderText(tr("birim_mm"))
            e2.setStyleSheet(_stil_normal())
            giris_grid.addWidget(e2, 1, 1)

            kutu_layout.addLayout(giris_grid)

            # Canlı toplam göstergesi
            toplam_lbl = QLabel(tr("dlg_bolme_oneri_toplam", toplam=uzunluk) + "  ✓")
            toplam_lbl.setStyleSheet(
                f"color:{RENKLER['success']}; font-size:9pt; font-weight:bold;")
            kutu_layout.addWidget(toplam_lbl)

            # Her iki alan değişince canlı kontrol — max_boy closure ile bağlanır
            def _kontrol(_, _uz=uzunluk, _sb=max_boy,
                         _e1=e1, _e2=e2, _lbl=toplam_lbl,
                         _sn=_stil_normal, _sh=_stil_hata, _st=_stil_tamam):
                try:
                    v1 = int(_e1.text().replace(",","").strip())
                    v2 = int(_e2.text().replace(",","").strip())
                    toplam = v1 + v2

                    if toplam != _uz:
                        _lbl.setText(
                            tr("dlg_bolme_oneri_toplam_hata", toplam=toplam, olmasi_gereken=_uz))
                        _lbl.setStyleSheet(
                            f"color:{RENKLER['danger']}; font-size:9pt; font-weight:bold;")
                        _e1.setStyleSheet(_sh() if v1 > _sb else _sn())
                        _e2.setStyleSheet(_sh() if v2 > _sb else _sn())
                    elif v1 > _sb or v2 > _sb:
                        sorun = []
                        if v1 > _sb: sorun.append(tr("dlg_bolme_oneri_parca1_buyuk", v1=v1, sb=_sb))
                        if v2 > _sb: sorun.append(tr("dlg_bolme_oneri_parca2_buyuk", v2=v2, sb=_sb))
                        _lbl.setText(tr("dlg_bolme_oneri_toplam", toplam=toplam) + "  ⚠  " + ' / '.join(sorun))
                        _lbl.setStyleSheet(
                            f"color:{RENKLER['orange']}; font-size:9pt; font-weight:bold;")
                        _e1.setStyleSheet(_sh() if v1 > _sb else _st())
                        _e2.setStyleSheet(_sh() if v2 > _sb else _st())
                    else:
                        _lbl.setText(tr("dlg_bolme_oneri_toplam", toplam=toplam) + "  ✓")
                        _lbl.setStyleSheet(
                            f"color:{RENKLER['success']}; font-size:9pt; font-weight:bold;")
                        _e1.setStyleSheet(_st())
                        _e2.setStyleSheet(_st())
                except ValueError:
                    _lbl.setText(tr("msg_gecersiz_sayi_girisi"))
                    _lbl.setStyleSheet(
                        f"color:{RENKLER['danger']}; font-size:9pt;")

            e1.textChanged.connect(_kontrol)
            e2.textChanged.connect(_kontrol)
            _kontrol(None)  # başlangıç durumunu göster

            # Atla seçeneği
            atla_row = QHBoxLayout()
            atla_cb = QCheckBox(tr("dlg_bolme_oneri_bu_parcayi_atla"))
            atla_cb.setStyleSheet(f"color: {RENKLER['text2']}; font-size: 8pt;")
            atla_row.addWidget(atla_cb)
            atla_row.addStretch()
            kutu_layout.addLayout(atla_row)

            inner_layout.addWidget(kutu)
            self._satirlar.append((poz, cinsi, kalite, uzunluk, adet, e1, e2, atla_cb, max_boy))

        inner_layout.addStretch()
        scroll.setWidget(inner)
        layout.addWidget(scroll)

        # Butonlar
        btn_frame = QFrame()
        btn_frame.setStyleSheet(f"background: {RENKLER['surface2']}; border-radius: 4px;")
        btn_row = QHBoxLayout(btn_frame)
        btn_row.setContentsMargins(12, 8, 12, 8)

        uygula_btn = QPushButton(tr("dlg_bolme_oneri_bol_ve_devam_et"))
        uygula_btn.setStyleSheet(f"""
            QPushButton {{
                background: {RENKLER['success']};
                color: white; border: none; border-radius: 5px;
                padding: 8px 16px; font-weight: bold; font-size: 10pt;
            }}
            QPushButton:hover {{ background: #2eb87a; }}
        """)
        uygula_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        uygula_btn.clicked.connect(self._uygula)
        btn_row.addWidget(uygula_btn)

        btn_row.addStretch()

        iptal_btn = QPushButton(tr("btn_kapat"))
        iptal_btn.setStyleSheet(f"""
            QPushButton {{
                background: {RENKLER['danger']};
                color: white; border: none; border-radius: 5px;
                padding: 8px 14px; font-weight: bold;
            }}
            QPushButton:hover {{ opacity: 0.85; }}
        """)
        iptal_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        iptal_btn.clicked.connect(self.reject)
        btn_row.addWidget(iptal_btn)

        layout.addWidget(btn_frame)

    def _uygula(self):
        """Parça listesini bölerek günceller."""
        parcalar = self._data.get("parcalar", [])
        hatalar  = []

        for poz, cinsi, kalite, uzunluk, adet, e1, e2, atla_cb, max_boy in self._satirlar:
            if atla_cb.isChecked():
                continue

            try:
                boy1 = int(e1.text().replace(",","").strip())
                boy2 = int(e2.text().replace(",","").strip())
            except ValueError:
                hatalar.append(f"{poz}: {tr('msg_gecersiz_sayi_girisi')}")
                continue

            if boy1 <= 0 or boy2 <= 0:
                hatalar.append(f"{poz}: {tr('dlg_bolme_oneri_parca_sifirdan_buyuk_olmali')}")
                continue
            if boy1 + boy2 != uzunluk:
                hatalar.append(f"{poz}: {boy1}+{boy2}={boy1+boy2} ≠ {uzunluk} ({tr('dlg_bolme_oneri_toplam_degismemeli')})")
                continue
            if boy1 > max_boy or boy2 > max_boy:
                hatalar.append(
                    f"{poz}: {tr('dlg_bolme_oneri_bolunen_parcalar_hala_buyuk', max_boy=max_boy)}")
                continue

            # Mevcut parçayı bul ve kaldır
            kaldirilan = False
            for i in range(len(parcalar) - 1, -1, -1):
                p = parcalar[i]
                if p.get("poz") == poz and p.get("cinsi") == cinsi:
                    del parcalar[i]
                    kaldirilan = True
                    break

            if not kaldirilan:
                hatalar.append(f"{poz}: {tr('msg_parca_listede_bulunamadi')}")
                continue

            # İki yeni parça ekle
            parcalar.append({
                "poz":     f"{poz}-A",
                "cinsi":   cinsi,
                "uzunluk": boy1,
                "adet":    adet,
                "kalite":  kalite,
            })
            parcalar.append({
                "poz":     f"{poz}-B",
                "cinsi":   cinsi,
                "uzunluk": boy2,
                "adet":    adet,
                "kalite":  kalite,
            })
            log.info(tr("log_parca_bolundu", poz=poz, uzunluk=uzunluk, boy1=boy1, boy2=boy2))

        if hatalar:
            QMessageBox.warning(self, tr("msg_uyari"),
                tr("msg_bazi_parcalar_uygulanamadi") + "\n\n" + "\n".join(hatalar))
            return

        from backend.veri import save_data
        save_data(self._data)
        self._uygulandi = True
        self.accept()

    def uygulandi_mi(self) -> bool:
        return self._uygulandi

# ─────────────────────────────────────────────
#  UYUMSUZLUK UYARI DİALOGU
# ─────────────────────────────────────────────
class _UyumsuzlukDlg(QDialog):
    def __init__(self, parent, kontrol):
        super().__init__(parent)
        self.setWindowTitle(tr("msg_uyari") + " — " + tr("stok_baslik"))
        self.setMinimumWidth(520)
        self.setStyleSheet(f"background: {RENKLER['bg']};")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 18, 24, 12)
        layout.setSpacing(8)

        lbl = QLabel(tr("dlg_uyumsuzluk_stok_uyumsuzluk_tespit_edildi"))
        lbl.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        lbl.setStyleSheet(f"color: {RENKLER['danger']};")
        layout.addWidget(lbl)

        aciklama = QLabel(tr("dlg_uyumsuzluk_opt_oncesi_sorunlari_incele"))
        aciklama.setStyleSheet(f"color: {RENKLER['text2']}; font-size: 9pt;")
        layout.addWidget(aciklama)

        metin = QTextEdit()
        metin.setReadOnly(True)
        metin.setFont(QFont("Consolas", 9))
        metin.setMinimumHeight(200)
        layout.addWidget(metin)

        SEP = "-" * 52 + "\n"
        html_parts = []

        if kontrol["eksik_profil"]:
            html_parts.append(
                f'<p style="color:{RENKLER["danger"]};font-weight:bold;">'
                f'{tr("dlg_uyumsuzluk_stokta_kaydi_olmayan_profil_kalite")}</p>'
                f'<p style="color:{RENKLER["text2"]};">{SEP}')
            for profil, kalite in kontrol["eksik_profil"]:
                html_parts.append(
                    f'[YOK]  {profil}  /  {kalite}<br>'
                    f'&nbsp;&nbsp;→ {tr("dlg_uyumsuzluk_std_boy_secilmezse_optimize_edilemez")}.<br>')
            html_parts.append('</p>')

        if kontrol["eksik_kalite"]:
            html_parts.append(
                f'<p style="color:#f0a030;font-weight:bold;">'
                f'{tr("dlg_uyumsuzluk_kalite_uyumsuzlugu")}</p>'
                f'<p style="color:{RENKLER["text2"]};">{SEP}')
            for profil, kalite, mevcut in kontrol["eksik_kalite"]:
                html_parts.append(
                    f'[!]  {profil}  /  {kalite}<br>'
                    f'&nbsp;&nbsp;{tr("dlg_uyumsuzluk_stokta_yalnizca")}: {", ".join(mevcut)}<br>')
            html_parts.append('</p>')

        if kontrol["uyumlu"]:
            html_parts.append(
                f'<p style="color:{RENKLER["success"]};font-weight:bold;">'
                f'{tr("dlg_uyumsuzluk_stokla_uyumlu")}</p>'
                f'<p style="color:{RENKLER["success"]};">{SEP}')
            for profil, kalite in kontrol["uyumlu"]:
                html_parts.append(f'[OK]  {profil}  /  {kalite}<br>')
            html_parts.append('</p>')

        metin.setHtml(
            f'<body style="background:{RENKLER["surface"]};'
            f'color:{RENKLER["text"]};">' +
            "".join(html_parts) + '</body>')

        btns = QDialogButtonBox()
        devam = btns.addButton(
            tr("dlg_uyumsuzluk_yine_de_devam_et"), QDialogButtonBox.ButtonRole.AcceptRole)
        iptal = btns.addButton(
            tr("dlg_uyumsuzluk_iptal_duzelt"), QDialogButtonBox.ButtonRole.RejectRole)
        devam.setStyleSheet(
            f"background:{RENKLER['accent']};color:white;padding:7px 14px;"
            f"border:none;border-radius:4px;font-weight:bold;")
        iptal.setStyleSheet(
            f"background:{RENKLER['danger']};color:white;padding:7px 14px;"
            f"border:none;border-radius:4px;font-weight:bold;")
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        layout.addWidget(btns)


# ─────────────────────────────────────────────
#  ONAY DİALOGU
# ─────────────────────────────────────────────
class _OnayDlg(QDialog):
    """Kalite bazlı stok planını gösterir, fiyat alır ve onay ister."""

    def __init__(self, parent, plan, fire_payi, son_strateji="buyuk_once"):
        super().__init__(parent)
        self.setWindowTitle(tr("opt_baslik") + " — " + tr("stok_plan"))
        self.setMinimumWidth(620)
        self.setMinimumHeight(500)
        self.resize(640, 680)
        self.setStyleSheet(f"background: {RENKLER['bg']};")

        self._plan           = plan
        self._secimler      = None
        self._fiyat_vars    = {}   # (profil, kalite) → QLineEdit
        self._rb_vars       = {}   # (profil, kalite) → QButtonGroup
        self._std_seciciler = {}   # tip_str → StandartBoySecici
        self._build(fire_payi, son_strateji)

    def _build(self, fire_payi, son_strateji):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 10)
        layout.setSpacing(8)

        # ── Başlık + strateji tek satırda
        baslik_row = QHBoxLayout()
        baslik = QLabel(tr("opt_lbl_strateji") + " " + tr("stok_plan"))
        baslik.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        baslik.setStyleSheet(f"color: {RENKLER['text']};")
        baslik_row.addWidget(baslik)
        baslik_row.addStretch()
        strateji_tr = {
            "buyuk_once": tr("opt_strateji_buyuk"),
            "kucuk_once": tr("opt_strateji_kucuk"),
            "eski_once":  tr("opt_strateji_eski"),
        }.get(son_strateji, son_strateji)
        str_lbl = QLabel(tr("opt_strateji_etiket", strateji=strateji_tr))
        str_lbl.setStyleSheet(
            f"color: {RENKLER['accent2']}; font-size: 8pt; font-style: italic;")
        baslik_row.addWidget(str_lbl)
        layout.addLayout(baslik_row)

        # ── Ana scroll area — tüm içerik buraya
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(f"background: {RENKLER['bg']}; border: none;")
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        inner = QWidget()
        inner.setStyleSheet(f"background: {RENKLER['bg']};")
        inner_layout = QVBoxLayout(inner)
        inner_layout.setContentsMargins(0, 0, 4, 0)
        inner_layout.setSpacing(8)

        # ── 1. Standart Boy Seçimi
        std_frame = QFrame()
        std_frame.setStyleSheet(
            f"background: {RENKLER['surface']}; border-radius: 6px;"
            f"border-left: 3px solid {RENKLER['accent']};")
        std_layout = QVBoxLayout(std_frame)
        std_layout.setContentsMargins(14, 10, 14, 10)
        std_layout.setSpacing(8)

        std_baslik_row = QHBoxLayout()
        std_lbl = QLabel("📏  " + tr("opt_std_boy_secimi"))
        std_lbl.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        std_lbl.setStyleSheet(f"color: {RENKLER['text']};")
        std_baslik_row.addWidget(std_lbl)
        std_baslik_row.addStretch()
        aciklama = QLabel(tr("opt_std_boy_aciklama"))
        aciklama.setStyleSheet(f"color: {RENKLER['text2']}; font-size: 8pt;")
        std_baslik_row.addWidget(aciklama)
        std_layout.addLayout(std_baslik_row)

        # Profil tiplerini belirle
        tipleri_bul = {}
        for profil in self._plan.keys():
            tip = profil_tip_belirle(profil)
            tipleri_bul.setdefault(tip, []).append(profil)
        if not tipleri_bul:
            tipleri_bul["PROFIL"] = []

        TIP_ETIKET = {
            "PROFIL": tr("profil_tipi_genel"),
            "CHS":    tr("profil_tipi_yuvarlak_boru"),
            "L":      tr("profil_tipi_kosebent"),
            "RHS":    tr("profil_tipi_kare_dikdortgen"),
            "LAMA":   tr("profil_tipi_lama_levha"),
            "CUBUK":  tr("profil_tipi_cubuk"),
        }

        for i, (tip, profiller) in enumerate(sorted(tipleri_bul.items())):
            if i > 0:
                ayrac = QFrame()
                ayrac.setFrameShape(QFrame.Shape.HLine)
                ayrac.setStyleSheet(f"background: {RENKLER['border']}; max-height:1px;")
                std_layout.addWidget(ayrac)

            tip_row = QHBoxLayout()
            tip_baslik = QLabel(TIP_ETIKET.get(tip, f"📦 {tip}"))
            tip_baslik.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            tip_baslik.setStyleSheet(f"color: {RENKLER['accent2']};")
            tip_baslik.setFixedWidth(130)
            tip_row.addWidget(tip_baslik)

            profil_ozet = QLabel(", ".join(profiller[:5]) + ("…" if len(profiller) > 5 else ""))
            profil_ozet.setStyleSheet(f"color: {RENKLER['text2']}; font-size: 8pt;")
            tip_row.addWidget(profil_ozet)
            std_layout.addLayout(tip_row)

            secici = StandartBoySecici(std_frame, varsayilan=6000, profil_tipi=tip)
            self._std_seciciler[tip] = secici
            std_layout.addWidget(secici)

        inner_layout.addWidget(std_frame)

        # ── Stoklu / stoksuz ayrımı
        stoklu_liste  = []
        stoksuz_liste = []
        for profil, grp in self._plan.items():
            for kalite, veri in grp.items():
                if veri["stok"]:
                    stoklu_liste.append((profil, kalite, veri["stok"]))
                else:
                    stoksuz_liste.append((profil, kalite))

        # ── 2. Stoksuz profiller — kompakt grid
        if stoksuz_liste:
            stoksuz_frame = QFrame()
            stoksuz_frame.setStyleSheet(
                f"background: {RENKLER['surface']}; border-radius: 6px;"
                f"border-left: 3px solid {RENKLER['danger']};")
            stoksuz_layout = QVBoxLayout(stoksuz_frame)
            stoksuz_layout.setContentsMargins(14, 10, 14, 10)
            stoksuz_layout.setSpacing(4)

            uyari_lbl = QLabel(
                "⚠  " + tr("opt_stoksuz_profiller_uyari"))
            uyari_lbl.setStyleSheet(
                f"color: {RENKLER['danger']}; font-size: 8pt; font-weight: bold;")
            stoksuz_layout.addWidget(uyari_lbl)

            # Grid: profil/kalite | TL/m etiketi | input
            grid = QGridLayout()
            grid.setSpacing(4)
            grid.setColumnStretch(0, 1)
            grid.setColumnStretch(2, 0)

            for row_i, (p, k) in enumerate(stoksuz_liste):
                isim = QLabel(f"{p} / {k}")
                isim.setStyleSheet(
                    f"color: {RENKLER['text']}; font-size: 9pt;")
                grid.addWidget(isim, row_i, 0)

                f_lbl = QLabel(tr("birim_tl_m") + ":")
                f_lbl.setStyleSheet(
                    f"color: {RENKLER['text2']}; font-size: 8pt;")
                f_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                grid.addWidget(f_lbl, row_i, 1)

                fv = QLineEdit()
                fv.setFixedWidth(75)
                fv.setFixedHeight(24)
                fv.setPlaceholderText("0")
                fv.setStyleSheet(
                    f"background: {RENKLER['surface2']}; color: {RENKLER['text']};"
                    f"border: 1px solid {RENKLER['border']}; border-radius: 3px;"
                    f"padding: 2px 6px; font-size: 9pt;")
                grid.addWidget(fv, row_i, 2)
                self._fiyat_vars[(p, k)] = fv

            stoksuz_layout.addLayout(grid)
            inner_layout.addWidget(stoksuz_frame)

        # ── 3. Stoklu profiller — kompakt kutular
        if stoklu_liste:
            stoklu_baslik = QLabel(tr("opt_stoklu_profiller"))
            stoklu_baslik.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
            stoklu_baslik.setStyleSheet(
                f"color: {RENKLER['text']}; padding-top: 4px;")
            inner_layout.addWidget(stoklu_baslik)

            for profil, kalite, stok_list in stoklu_liste:
                toplam_parca = sum(item[1] for item in
                                   self._plan[profil][kalite]["plist"])

                kutu = QFrame()
                kutu.setStyleSheet(
                    f"background: {RENKLER['surface']}; border-radius: 5px;"
                    f"border: 1px solid {RENKLER['border']};")
                kutu_layout = QVBoxLayout(kutu)
                kutu_layout.setContentsMargins(12, 8, 12, 8)
                kutu_layout.setSpacing(5)

                # ── Üst satır: profil başlığı + toplam parça
                baslik_row2 = QHBoxLayout()
                kbaslik = QLabel(f"  {profil}  /  {kalite}")
                kbaslik.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
                kbaslik.setStyleSheet(f"color: {RENKLER['accent']};")
                baslik_row2.addWidget(kbaslik)
                baslik_row2.addStretch()
                parca_badge = QLabel(tr("opt_parca_adet", count=toplam_parca))
                parca_badge.setStyleSheet(
                    f"color: {RENKLER['text2']}; font-size: 8pt;"
                    f"background: {RENKLER['surface2']}; border-radius: 3px; padding: 1px 6px;")
                baslik_row2.addWidget(parca_badge)
                kutu_layout.addLayout(baslik_row2)

                # ── Orta: stok listesi + stok biterse seçimi YAN YANA
                orta_row = QHBoxLayout()
                orta_row.setSpacing(16)

                # Sol: mevcut stok
                stok_col = QVBoxLayout()
                stok_col.setSpacing(1)
                stok_ust = QLabel(tr("opt_mevcut_stok") + ":")
                stok_ust.setStyleSheet(
                    f"color: {RENKLER['text2']}; font-size: 8pt; font-weight: bold;")
                stok_col.addWidget(stok_ust)
                for boy, adet in sorted(stok_list, reverse=True):
                    s_lbl = QLabel(tr("opt_stok_boy_adet", boy=boy, adet=adet))
                    s_lbl.setStyleSheet(
                        f"color: {RENKLER['success']}; font-size: 9pt;")
                    stok_col.addWidget(s_lbl)
                stok_col.addStretch()
                orta_row.addLayout(stok_col)

                # Dikey ayraç
                v_sep = QFrame()
                v_sep.setFrameShape(QFrame.Shape.VLine)
                v_sep.setStyleSheet(f"background: {RENKLER['border']}; max-width: 1px;")
                orta_row.addWidget(v_sep)

                # Sağ: stok biterse + fiyat
                sag_col = QVBoxLayout()
                sag_col.setSpacing(4)

                biterse_lbl = QLabel(tr("opt_stok_biterse") + ":")
                biterse_lbl.setStyleSheet(
                    f"color: {RENKLER['text2']}; font-size: 8pt; font-weight: bold;")
                sag_col.addWidget(biterse_lbl)

                bg = QButtonGroup(kutu)
                self._rb_vars[(profil, kalite)] = bg
                for deger, etiket in [
                    (0, tr("opt_std_boy_kullan")),
                    (1, tr("opt_sadece_stokla_sinirla")),
                ]:
                    rb = QRadioButton(etiket)
                    rb.setStyleSheet(
                        f"color: {RENKLER['text']}; font-size: 9pt;")
                    if deger == 0:
                        rb.setChecked(True)
                    bg.addButton(rb, deger)
                    sag_col.addWidget(rb)

                # Fiyat — inline küçük
                fiyat_row = QHBoxLayout()
                fiyat_row.setSpacing(4)
                f_lbl = QLabel(tr("opt_std_boy_tl_m") + ":")
                f_lbl.setStyleSheet(
                    f"color: {RENKLER['text2']}; font-size: 8pt;")
                fiyat_row.addWidget(f_lbl)
                fv = QLineEdit()
                fv.setFixedWidth(70)
                fv.setFixedHeight(24)
                fv.setPlaceholderText("0")
                fv.setStyleSheet(
                    f"background: {RENKLER['surface2']}; color: {RENKLER['text']};"
                    f"border: 1px solid {RENKLER['border']}; border-radius: 3px;"
                    f"padding: 2px 6px; font-size: 9pt;")
                fiyat_row.addWidget(fv)
                fiyat_row.addStretch()
                sag_col.addLayout(fiyat_row)
                sag_col.addStretch()

                self._fiyat_vars[(profil, kalite)] = fv
                orta_row.addLayout(sag_col)
                kutu_layout.addLayout(orta_row)
                inner_layout.addWidget(kutu)

        inner_layout.addStretch()
        scroll.setWidget(inner)
        layout.addWidget(scroll)

        # ── Butonlar
        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(0, 4, 0, 0)

        onayla = QPushButton(tr("opt_onayla_ve_optimize_et"))
        onayla.setStyleSheet(
            f"background:{RENKLER['success']};color:white;padding:8px 18px;"
            f"border:none;border-radius:5px;font-weight:bold;font-size:10pt;")
        onayla.setCursor(Qt.CursorShape.PointingHandCursor)
        onayla.clicked.connect(self._onayla)
        btn_row.addWidget(onayla)
        btn_row.addStretch()

        iptal = QPushButton(tr("btn_iptal"))
        iptal.setStyleSheet(
            f"background:{RENKLER['danger']};color:white;padding:8px 14px;"
            f"border:none;border-radius:5px;font-weight:bold;")
        iptal.setCursor(Qt.CursorShape.PointingHandCursor)
        iptal.clicked.connect(self.reject)
        btn_row.addWidget(iptal)
        layout.addLayout(btn_row)

    def _oku_fiyat(self, profil, kalite):
        try:
            raw = self._fiyat_vars.get((profil, kalite))
            if raw is None:
                return 0.0
            val = raw.text().strip().replace(",", ".")
            return float(val) if val else 0.0
        except Exception:
            return 0.0

    def _onayla(self):
        def _std_boy_profil_icin(profil: str) -> int:
            tip = profil_tip_belirle(profil)
            secici = self._std_seciciler.get(tip) or next(iter(self._std_seciciler.values()), None)
            return secici.secili_boy() if secici else 6000
        secimler = {}

        for profil, grp in self._plan.items():
            for kalite, veri in grp.items():
                if profil not in secimler:
                    secimler[profil] = {}
                std_boy = _std_boy_profil_icin(profil)
                if veri["stok"]:
                    bg  = self._rb_vars.get((profil, kalite))
                    idx = bg.checkedId() if bg else 0
                    secimler[profil][kalite] = {
                        "stok_list": veri["stok"],
                        "std_boy":   std_boy if idx == 0 else None,
                        "fiyat_m":   self._oku_fiyat(profil, kalite),
                    }
                else:
                    secimler[profil][kalite] = {
                        "stok_list": [],
                        "std_boy":   std_boy,
                        "fiyat_m":   self._oku_fiyat(profil, kalite),
                    }

        self._secimler = secimler
        self.accept()

    def exec_get(self):
        """Dialog'u çalıştır; onaylandıysa secimler dict'ini, iptalde None döner."""
        if self.exec() == QDialog.DialogCode.Accepted:
            return self._secimler
        return None


# ─────────────────────────────────────────────
#  PDF EXPORT SEÇİM DIALOGU
# ─────────────────────────────────────────────
class QPDFExportDialog(QDialog):
    """PDF export türü seçim dialogu."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("dlg_pdf_export_secenekleri_baslik"))
        self.setMinimumWidth(400)
        self.setStyleSheet(APP_STYLE)

        self._secim = None

        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)

        # Başlık
        baslik = QLabel("📄 PDF Rapor Türü Seçin")
        baslik.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        baslik.setStyleSheet(f"color: {RENKLER['text']}; padding: 10px 0;")
        layout.addWidget(baslik)

        # Açıklama
        aciklama = QLabel("Oluşturmak istediğiniz PDF raporunu seçin:")
        aciklama.setStyleSheet(f"color: {RENKLER['text2']}; font-size: 10pt; padding-bottom: 10px;")
        layout.addWidget(aciklama)

        # Radio butonlar
        self.radio_group = QButtonGroup(self)

        secenekler = [
            ("kesim_karti", "📋 Kesim Kartı", "Operatör kesim talimatları ve çubuk şemaları"),
            ("malzeme", "📦 Malzeme Listesi", "Malzeme ihtiyaç listesi ve sipariş formu"),
            ("gorsel", "🎨 Görsel Kesim Planı", "Renkli kesim planı şemaları (her profil için ayrı)"),
            ("tumunu", "📚 Tümünü Oluştur", "Tüm PDF raporlarını birlikte oluştur"),
        ]

        for i, (key, baslik_text, aciklama_text) in enumerate(secenekler):
            # Kart container
            kart = QFrame()
            kart.setStyleSheet(f"""
                QFrame {{
                    background: {RENKLER['surface']};
                    border: 1px solid {RENKLER['border']};
                    border-radius: 6px;
                    padding: 10px;
                }}
                QFrame:hover {{
                    border: 1px solid {RENKLER['accent']};
                    background: {RENKLER['bg']};
                }}
            """)

            kart_layout = QHBoxLayout(kart)
            kart_layout.setContentsMargins(10, 10, 10, 10)

            # Radio button
            radio = QRadioButton()
            radio.setProperty("pdf_type", key)
            if i == 0:  # İlk seçenek varsayılan
                radio.setChecked(True)
            self.radio_group.addButton(radio, i)
            kart_layout.addWidget(radio)

            # Metin kısmı
            metin_layout = QVBoxLayout()
            metin_layout.setSpacing(3)

            baslik_lbl = QLabel(baslik_text)
            baslik_lbl.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
            baslik_lbl.setStyleSheet(f"color: {RENKLER['text']};")
            metin_layout.addWidget(baslik_lbl)

            aciklama_lbl = QLabel(aciklama_text)
            aciklama_lbl.setStyleSheet(f"color: {RENKLER['text2']}; font-size: 9pt;")
            aciklama_lbl.setWordWrap(True)
            metin_layout.addWidget(aciklama_lbl)

            kart_layout.addLayout(metin_layout, 1)

            # Karta tıklandığında radio'yu seç
            kart.mousePressEvent = lambda e, r=radio: r.setChecked(True)

            layout.addWidget(kart)

        layout.addSpacing(10)

        # Butonlar
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        iptal_btn = QPushButton("İptal")
        iptal_btn.setFixedHeight(35)
        iptal_btn.setMinimumWidth(100)
        iptal_btn.setStyleSheet(f"""
            QPushButton {{
                background: {RENKLER['surface']};
                color: {RENKLER['text']};
                border: 1px solid {RENKLER['border']};
                border-radius: 4px;
                font-size: 10pt;
                padding: 5px 15px;
            }}
            QPushButton:hover {{
                background: {RENKLER['bg']};
            }}
        """)
        iptal_btn.clicked.connect(self.reject)
        btn_layout.addWidget(iptal_btn)

        olustur_btn = QPushButton("PDF Oluştur")
        olustur_btn.setFixedHeight(35)
        olustur_btn.setMinimumWidth(120)
        olustur_btn.setStyleSheet(f"""
            QPushButton {{
                background: {RENKLER['accent']};
                color: white;
                border: none;
                border-radius: 4px;
                font-size: 10pt;
                font-weight: bold;
                padding: 5px 15px;
            }}
            QPushButton:hover {{
                background: {RENKLER['accent2']};
            }}
        """)
        olustur_btn.clicked.connect(self._onay)
        btn_layout.addWidget(olustur_btn)

        layout.addLayout(btn_layout)

    def _onay(self):
        """Seçilen türü kaydet ve dialogu kapat."""
        checked_btn = self.radio_group.checkedButton()
        if checked_btn:
            self._secim = checked_btn.property("pdf_type")
        self.accept()

    def secim(self):
        """Seçilen PDF türünü döndürür."""
        return self._secim
