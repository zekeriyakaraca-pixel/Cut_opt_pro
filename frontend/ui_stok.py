"""
qt_stok.py — PySide6 Stok Yönetimi sayfası  (v2 — UI iyileştirme)
"""
import os
from datetime import datetime

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QLineEdit, QComboBox, QDialog,
    QMessageBox, QFileDialog, QAbstractItemView,
    QTableWidgetItem, QFrame, QSizePolicy, QSpacerItem
)
from PySide6.QtCore import Qt, QAbstractTableModel, Signal, QModelIndex, QTimer
from PySide6.QtGui import QFont, QColor, QBrush

from backend.config import RENKLER, PROFIL_STANDARTLARI, STOK_EXCEL_FILE, profil_listesi_gruplu, get_kg_m
from backend.dogrula import GECERLI_KALITELER
from backend.i18n import tr
from frontend.dialogs.license_guard import check_feature, check_limit
from controllers.stok_controller import StokController
from backend.core.business.cost_service import CostService
from backend.core.business.batch_service import BatchService
from frontend.widgets import (
    qt_btn, qt_icon_btn, qt_action_btn, qt_table_view, ComboDelegate, toast
)
from frontend.widgets.search_bar import SearchBar
from frontend.widgets.progress_dialog import ProgressDialog
from frontend.state.signals import get_signals

class _StokTableModel(QAbstractTableModel):
    itemChanged = Signal(object, int, str)

    def __init__(self, veri_listesi, sutun_isimleri, parent=None):
        super().__init__(parent)
        self.goster = veri_listesi
        self._cols = sutun_isimleri

    def update_data(self, yeni_veri):
        self.beginResetModel()
        self.goster = yeni_veri
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()): return len(self.goster)
    def columnCount(self, parent=QModelIndex()): return len(self._cols)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.DisplayRole and orientation == Qt.Orientation.Horizontal:
            return self._cols[section]
        return None

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid(): return None
        row, col = index.row(), index.column()
        real_i, s = self.goster[row]

        if role == Qt.ItemDataRole.DisplayRole or role == Qt.ItemDataRole.EditRole:
            if col == 0: return s["cinsi"]
            if col == 1: return str(s["stok_boyu"])
            if col == 2: return str(s["adet"])
            if col == 3: return s.get("kalite", "S235JR")
            if col == 4: 
                f = s.get("fiyat_m", 0)
                return f"{f:.2f}" if f else ""
            if col == 5:
                f = s.get("fiyat_m", 0)
                b = s.get("stok_boyu", 0)
                a = s.get("adet", 0)
                if not f or not b or not a: return ""
                return f"{(b * a / 1000.0) * f:.2f}"
            if col == 6: return str(s.get("tarih", ""))
            if col == 7: return str(s.get("notlar", ""))

        elif role == Qt.ItemDataRole.UserRole:
            return real_i

        elif role == Qt.ItemDataRole.TextAlignmentRole:
            if col == 7: return int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            return int(Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignVCenter)

        elif role == Qt.ItemDataRole.BackgroundRole:
            if col == 2:
                adet = s["adet"]
                if adet == 0: return QBrush(QColor("#2a0a0a"))
                elif adet <= 3: return QBrush(QColor("#2a1508"))
                else: return QBrush(QColor("#062018"))

        elif role == Qt.ItemDataRole.ForegroundRole:
            if col == 2:
                adet = s["adet"]
                if adet == 0: return QBrush(QColor("#e05252"))
                elif adet <= 3: return QBrush(QColor("#f97316"))
                else: return QBrush(QColor("#34d399"))

    def flags(self, index):
        if index.column() == 5:
            return Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable
        return Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEditable

    def setData(self, index, value, role=Qt.ItemDataRole.EditRole):
        if role == Qt.ItemDataRole.EditRole:
            self.itemChanged.emit(self.goster[index.row()], index.column(), str(value).strip())
            return True
        return False
        
    def get_real_i(self, row):
        return self.goster[row][0]

    def setHorHeaders(self, headers):
        """Tablo sütun başlıklarını günceller (retranslate için)."""
        self._cols = headers
        self.headerDataChanged.emit(
            Qt.Orientation.Horizontal, 0, len(self._cols) - 1
        )

class StokPage(QWidget):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self._ctrl = StokController(app.data)
        self._cost_service = CostService()
        self._batch_service = BatchService()
        # 300ms debounce: her tuş vuruşunda değil, duraksamada filtrele
        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.setInterval(300)
        self._search_timer.timeout.connect(self.refresh)
        self._build()

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 22, 28, 16)
        layout.setSpacing(10)

        # ── Başlık
        self._baslik_lbl = QLabel(f"📦  {tr('stok_yonetimi')}")
        self._baslik_lbl.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        self._baslik_lbl.setStyleSheet(f"color: {RENKLER['text']};")
        layout.addWidget(self._baslik_lbl)

        # ── Araç çubuğu: sol grup + sağ tehlikeli işlemler
        toolbar = QHBoxLayout()
        toolbar.setSpacing(6)

        self._toolbar_btn_specs = [
            ("btn_stok_ekle",       self.ekle_dialog,     RENKLER["accent"]),
            ("btn_excel_yukle",     self.excel_yukle,     RENKLER["surface2"]),
            ("btn_csv_import",      self.csv_import,      RENKLER["accent2"]),
            ("btn_excel_export",    self.excel_export,    RENKLER["success"]),
            ("btn_stok_dosyasi_ac", self.stok_dosyasi_ac, "#5c6bc0"),
        ]
        self._toolbar_btns = []
        for key, cb, color in self._toolbar_btn_specs:
            b = qt_btn(self, tr(key), cb, color)
            toolbar.addWidget(b)
            self._toolbar_btns.append(b)

        toolbar.addStretch()
        toolbar.addWidget(qt_action_btn(self, "sil", self.sil,
                                        tooltip="Seçili satırı sil"))
        toolbar.addWidget(qt_action_btn(self, "temizle", self.temizle,
                                        tooltip="Tüm stoku temizle"))

        layout.addLayout(toolbar)

        # ── Arama ve Filtreler (SearchBar widget)
        self.search_bar = SearchBar(profil_listesi=[])
        self.search_bar.arama_degisti.connect(self._on_search_changed)
        layout.addWidget(self.search_bar)

        # ── Kalite filtresi (SearchBar'dan ayrı)
        flt_frame = QFrame()
        flt_frame.setStyleSheet(
            f"background: {RENKLER['surface']}; border-radius: 6px;")
        flt = QHBoxLayout(flt_frame)
        flt.setContentsMargins(14, 8, 14, 8)
        flt.setSpacing(10)

        flt.addWidget(QLabel(tr("tablo_kalite") + ":"))
        self.filtre_kalite_cb = QComboBox()
        self.filtre_kalite_cb.setFixedWidth(120)
        self.filtre_kalite_cb.currentTextChanged.connect(self.refresh)
        flt.addWidget(self.filtre_kalite_cb)

        flt.addStretch()

        self.ozet_lbl = QLabel("")
        self.ozet_lbl.setStyleSheet(
            f"color: {RENKLER['text2']}; font-size: 8pt;")
        flt.addWidget(self.ozet_lbl)

        layout.addWidget(flt_frame)

        # ── Excel yolu
        self.excel_lbl = QLabel("")
        self.excel_lbl.setStyleSheet(f"color: {RENKLER['text2']}; font-size: 8pt;")
        layout.addWidget(self.excel_lbl)

        # ── Tablo
        cols = [tr("tablo_cinsi"), tr("tablo_stok_boyu"), tr("tablo_adet"),
                tr("tablo_kalite"), tr("tablo_fiyat"), tr("tablo_maliyet"), tr("tablo_tarih"), tr("tablo_notlar")]
        self.tree  = qt_table_view(self)
        self.model = _StokTableModel([], cols)
        self.tree.setModel(self.model)
        
        from PySide6.QtWidgets import QHeaderView
        header = self.tree.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(6, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(7, QHeaderView.ResizeMode.Stretch)
        self.tree.setEditTriggers(
            QAbstractItemView.EditTrigger.DoubleClicked |
            QAbstractItemView.EditTrigger.SelectedClicked)
        
        self.model.itemChanged.connect(self._on_item_changed)

        self._profil_delegate = ComboDelegate(self.tree, profil_listesi_gruplu())
        self._kalite_delegate = ComboDelegate(self.tree, sorted(GECERLI_KALITELER))
        self.tree.setItemDelegateForColumn(0, self._profil_delegate)
        self.tree.setItemDelegateForColumn(3, self._kalite_delegate)

        layout.addWidget(self.tree)
        self._excel_lbl_guncelle()
        self._editing = False

        # Drag & Drop Overlay
        self.drop_overlay = QFrame(self)
        self.drop_overlay.setStyleSheet(f"""
            QFrame {{
                background-color: rgba(10, 18, 32, 220);
                border: 4px dashed {RENKLER['accent']};
                border-radius: 12px;
            }}
        """)
        overlay_layout = QVBoxLayout(self.drop_overlay)
        overlay_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        drop_lbl = QLabel(tr("drop_excel_csv"))
        drop_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        drop_lbl.setStyleSheet(f"color: {RENKLER['accent2']}; font-size: 24pt; font-weight: bold; background: transparent; border: none;")
        overlay_layout.addWidget(drop_lbl)
        self.drop_overlay.hide()
        self.setAcceptDrops(True)

    def _excel_lbl_guncelle(self):
        if self._ctrl.excel_dosyasi_var_mi():
            self.excel_lbl.setText(tr("stok_dosya_mevcut", yol=self._ctrl.excel_dosyasi_yolu()))
            self.excel_lbl.setStyleSheet(f"color: {RENKLER['accent2']}; font-size: 8pt;")
        else:
            self.excel_lbl.setText(
                tr("stok_dosya_yok_uyari", yol=self._ctrl.excel_dosyasi_yolu()))
            self.excel_lbl.setStyleSheet(f"color: {RENKLER['danger']}; font-size: 8pt;")

    def refresh(self):
        self._ctrl = StokController(self.app.data)  # veri değişmiş olabilir
        self._editing = True

        # Profil listesini güncelle (SearchBar için)
        profiller = self._ctrl.profil_listesi()
        self.search_bar.update_profil_listesi(profiller)

        # Kalite listesini güncelle
        kaliteler = ["Tümü"] + self._ctrl.kalite_listesi()
        cur = self.filtre_kalite_cb.currentText()
        self.filtre_kalite_cb.blockSignals(True)
        self.filtre_kalite_cb.clear()
        self.filtre_kalite_cb.addItems(kaliteler)
        idx = self.filtre_kalite_cb.findText(cur)
        self.filtre_kalite_cb.setCurrentIndex(idx if idx >= 0 else 0)
        self.filtre_kalite_cb.blockSignals(False)

        # SearchBar'dan filtreleri al
        arama_text = self.search_bar.get_text()
        filtreler = self.search_bar.get_filters()
        fp = filtreler["profil_filtre"]
        fk = self.filtre_kalite_cb.currentText()

        # Controller'dan veriyi çek
        goster = self._ctrl.stok_listesi_al(
            profil_filtre=fp,
            kalite_filtre=fk,
            arama=arama_text,
            siralama=filtreler["siralama"],
            siralama_yon=filtreler["siralama_yon"]
        )

        self.model.update_data(goster)

        toplam = sum(s["adet"] for _, s in goster)
        self.ozet_lbl.setText(tr("ozet_kayit_adet", kayit=len(goster), toplam=toplam))
        self._excel_lbl_guncelle()
        self._editing = False

    def _on_item_changed(self, tup, col, yeni):
        if self._editing: return
        real_i, kayit = tup
        col_map = ["cinsi","stok_boyu","adet","kalite","fiyat_m","_maliyet","tarih","notlar"]
        key     = col_map[col]

        # Maliyet sütunu düzenlenemez
        if key == "_maliyet":
            return
        hata = self._ctrl.stok_guncelle(real_i, key, yeni, undo_stack=self.app._undo_stack)
        if hata:
            QMessageBox.critical(self, "Düzenleme Hatası", hata)
        else:
            toast(self, tr("msg_guncellendi", key=key), "success")
        self.refresh()

    def _on_search_changed(self, text: str, filters: dict):
        """SearchBar'dan arama/filtre değiştiğinde debounce ile yeniler."""
        self._search_timer.start()   # önceki zamanlayıcıyı sıfırlayarak 300ms bekle

    def filtre_temizle(self):
        self.search_bar.clear()
        self.filtre_kalite_cb.setCurrentIndex(0)
        self.refresh()

    def retranslate(self):
        """Dil değiştiğinde başlık ve butonları anlık günceller."""
        self._baslik_lbl.setText(f"📦  {tr('stok_yonetimi')}")
        for btn, (key, _, _) in zip(self._toolbar_btns, self._toolbar_btn_specs):
            btn.setText(tr(key))
        # Tablo başlıklarını güncelle
        yeni_cols = [tr("tablo_cinsi"), tr("tablo_stok_boyu"), tr("tablo_adet"),
                     tr("tablo_kalite"), tr("tablo_fiyat"), tr("tablo_maliyet"),
                     tr("tablo_tarih"), tr("tablo_notlar")]
        self.model.setHorHeaders(yeni_cols)

    def ekle_dialog(self):
        dlg = _StokEkleDlg(self, self.app, self._ctrl)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.refresh()
            toast(self, "Stok kaydı eklendi", "success")

    def sil(self):
        secili = self.tree.selectionModel().selectedRows()
        if not secili:
            QMessageBox.warning(self, tr("msg_uyari"), tr("msg_satir_sec")); return
        if QMessageBox.question(self, tr("msg_onay"),
                tr("msg_silme_onay", n=len(secili))
                ) != QMessageBox.StandardButton.Yes: return
        real_idxs = sorted(set(self.model.get_real_i(r.row()) for r in secili), reverse=True)
        n = self._ctrl.stok_sil(real_idxs, undo_stack=self.app._undo_stack)
        self.refresh()
        toast(self, tr("msg_n_kayit_silindi", n=n), "warning")

    def temizle(self):
        if not self.app.data["stok"]:
            QMessageBox.information(self, tr("msg_bilgi"), tr("msg_stok_bos")); return
        if QMessageBox.question(self, tr("msg_onay"),
                tr("msg_stok_sil_onay")
                ) != QMessageBox.StandardButton.Yes: return
        self._ctrl.stok_temizle()
        self.refresh()
        toast(self, tr("msg_stok_temizlendi"), "warning")

    def excel_yukle(self):
        # Trial kullanıcıları da butonla yükleyebiliyor (limitli)
        if not check_feature(self, self.app, "batch_import"):
            return
        dosya, _ = QFileDialog.getOpenFileName(
            self, "Stok Excel Seç",
            os.path.dirname(STOK_EXCEL_FILE),
            "Excel (*.xlsx);;Tümü (*.*)")
        if not dosya: return
        self._process_excel(dosya)

    def _process_excel(self, dosya):
        try:
            ret = QMessageBox.question(self, "Yükleme Modu",
                "Mevcut stoğun üzerine eklensin mi?\n\n"
                "Evet → Üstüne ekle\nHayır → Temizleyip yükle",
                QMessageBox.StandardButton.Yes |
                QMessageBox.StandardButton.No  |
                QMessageBox.StandardButton.Cancel)
            if ret == QMessageBox.StandardButton.Cancel: return
            mod = "ekle" if ret == QMessageBox.StandardButton.Yes else "degistir"
            
            # Limit kontrolü
            res = getattr(self.app, "_license_result", None)
            max_s = -1
            if res:
                max_s = res.ozellikler.get("max_parca", -1)

            n, hatalar = self._ctrl.excel_yukle(dosya, mod, max_total=max_s)

            limit_uyarisi = next((h for h in hatalar if h.startswith("limit:")), None)
            diger_hatalar = [h for h in hatalar if not h.startswith("limit:")]

            if diger_hatalar:
                QMessageBox.warning(self, "Uyarı", "\n".join(diger_hatalar))
            
            if limit_uyarisi:
                QMessageBox.information(self, "Lisans Sınırı", limit_uyarisi.replace("limit:", ""))

            if n > 0:
                self.refresh()
                toast(self, f"{n} stok kaydı yüklendi", "success")
        except Exception as e:
            QMessageBox.critical(self, "Hata", str(e))

    def excel_export(self):
        if not check_feature(self, self.app, "excel_export"):
            return
        try:
            self._ctrl.excel_export()
            self.refresh()
            toast(self, tr("msg_excel_aktar_basarili"), "success")
        except Exception as e:
            QMessageBox.critical(self, "Hata", str(e))

    def csv_import(self):
        if not check_feature(self, self.app, "batch_import"):
            return
        dosya, _ = QFileDialog.getOpenFileName(
            self, "CSV Dosyası Seç", "", "CSV Files (*.csv);;All Files (*.*)")
        if not dosya:
            return
        self._process_csv(dosya)

    def _process_csv(self, dosya):
        progress = ProgressDialog(self, "CSV İçe Aktarma")
        progress.show()

        try:
            progress.set_progress(0, 100, tr("csv_okunuyor"))
            rows, errors = self._batch_service.csv_oku(dosya, tip="stok")

            if progress.is_cancelled():
                progress.fail(tr("csv_iptal"))
                return

            if not rows and errors:
                progress.fail(tr("csv_dogrulaniyor") + ":\n" + "\n".join(errors[:5]))
                return

            progress.set_progress(30, 100, tr("csv_dogrulaniyor"))
            valid_rows, val_errors = self._batch_service.validate_batch(rows, tip="stok")

            if progress.is_cancelled():
                progress.fail("İşlem kullanıcı tarafından iptal edildi.")
                return

            if not valid_rows:
                progress.fail("\n".join(val_errors[:10]))
                return

            # Kayıt ekleme döngüsü (Limitli)
            res = getattr(self.app, "_license_result", None)
            max_s = -1
            if res:
                max_s = res.ozellikler.get("max_parca", -1)

            progress.set_progress(60, 100, tr("csv_ekleniyor", n=len(valid_rows)))
            
            eklenen = 0
            atlanan = 0
            for k, row in enumerate(valid_rows):
                if progress.is_cancelled():
                    progress.fail(tr("csv_iptal"))
                    return

                if max_s > 0 and len(self.app.data["stok"]) >= max_s:
                    atlanan = len(valid_rows) - k
                    break

                self.app.data["stok"].append(row)
                eklenen += 1
                if k % 10 == 0:
                    progress.set_progress(60 + int((k / len(valid_rows)) * 30), 100,
                                        f"{k}/{len(valid_rows)} kayıt eklendi...")

            progress.set_progress(100, 100, tr("csv_tamamlandi"))
            summary = tr("csv_basarili_mesaj", n=eklenen)
            if atlanan > 0:
                summary += f"\n\nLisans sınırınız ({max_s}) nedeniyle {atlanan} kayıt atlandı."
            if val_errors:
                summary += f"\n" + tr("csv_hata_mesaj", n=len(val_errors))

            progress.finish(summary, val_errors[:20] if val_errors else None)
            self.refresh()
            toast(self, tr("n_kayit_eklendi", n=eklenen), "success")

        except Exception as e:
            progress.fail(f"Beklenmeyen hata:\n{str(e)}")

    def stok_dosyasi_ac(self):
        """stok.xlsx dosyasını açar. Dosya yoksa önce oluşturur."""
        if not os.path.exists(STOK_EXCEL_FILE):
            # Dosya yoksa otomatik olarak oluştur (Soru sormadan, kullanıcı deneyimi için)
            try:
                self._ctrl.excel_export()
                import logging
                logging.getLogger(__name__).info(f"stok.xlsx otomatik oluşturuldu: {STOK_EXCEL_FILE}")
            except Exception as e:
                QMessageBox.critical(self, tr("msg_hata"), f"Dosya oluşturulamadı: {e}")
                return

        try:
            os.startfile(STOK_EXCEL_FILE)
        except Exception as e:
            QMessageBox.critical(self, tr("msg_hata"),
                tr("msg_dosya_acilamadi", e=e, yol=STOK_EXCEL_FILE))

    # --- DRAG & DROP EVENTS ---
    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, 'drop_overlay'):
            self.drop_overlay.setGeometry(self.rect())

    def dragEnterEvent(self, event):
        # Sürükle-bırak sadece Pro sürümünde aktif
        if not check_feature(self, self.app, "drag_drop"):
            event.ignore()
            return

        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            if urls:
                path = urls[0].toLocalFile().lower()
                if path.endswith('.xlsx') or path.endswith('.csv'):
                    event.acceptProposedAction()
                    self.drop_overlay.raise_()
                    self.drop_overlay.show()
                    return
        event.ignore()

    def dragLeaveEvent(self, event):
        if hasattr(self, 'drop_overlay'):
            self.drop_overlay.hide()

    def dropEvent(self, event):
        if hasattr(self, 'drop_overlay'):
            self.drop_overlay.hide()
        
        # Sürükle-bırak kontrolü
        if not check_feature(self, self.app, "drag_drop"):
            return

        urls = event.mimeData().urls()
        if urls:
            path = urls[0].toLocalFile()
            if path.lower().endswith('.xlsx'):
                self._process_excel(path)
            elif path.lower().endswith('.csv'):
                self._process_csv(path)


class _StokEkleDlg(QDialog):
    def __init__(self, parent, app, ctrl: "StokController"):
        super().__init__(parent)
        self.app   = app
        self._ctrl = ctrl
        self.setWindowTitle(tr("dlg_stok_ekle_baslik"))
        self.setFixedWidth(440)
        self.setStyleSheet(f"background: {RENKLER['surface']};")
        self._uyari_goruldu = False
        self._build()

    def _build(self):
        from PySide6.QtWidgets import QFormLayout, QPushButton
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 16)
        layout.setSpacing(0)

        baslik = QLabel(tr("dlg_stok_ekle_yeni"))
        baslik.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        baslik.setStyleSheet(f"color: {RENKLER['text']};")
        layout.addWidget(baslik)

        ayrac = QFrame()
        ayrac.setFrameShape(QFrame.Shape.HLine)
        ayrac.setStyleSheet(f"color: {RENKLER['border']}; margin: 10px 0;")
        layout.addWidget(ayrac)

        form = QGridLayout()
        form.setVerticalSpacing(10)
        form.setHorizontalSpacing(14)

        def lbl(t):
            l = QLabel(t)
            l.setStyleSheet(f"color: {RENKLER['text']}; font-size: 10pt;")
            return l

        # Profil
        form.addWidget(lbl(tr("form_profil_cinsi")), 0, 0)
        self.cinsi_cb = QComboBox()
        self.cinsi_cb.addItems(profil_listesi_gruplu())
        self.cinsi_cb.currentTextChanged.connect(self._cinsi_sec)
        form.addWidget(self.cinsi_cb, 0, 1)

        form.addWidget(lbl(tr("form_stok_boyu")), 1, 0)
        self.stok_boyu_e = QLineEdit("6000")
        form.addWidget(self.stok_boyu_e, 1, 1)

        form.addWidget(lbl(tr("tablo_adet")), 2, 0)
        self.adet_e = QLineEdit("1")
        form.addWidget(self.adet_e, 2, 1)

        form.addWidget(lbl(tr("tablo_kalite")), 3, 0)
        self.kalite_cb = QComboBox()
        self.kalite_cb.addItems(sorted(GECERLI_KALITELER))
        self.kalite_cb.setEditable(True)
        form.addWidget(self.kalite_cb, 3, 1)

        form.addWidget(lbl(tr("form_fiyat")), 4, 0)
        self.fiyat_e = QLineEdit("0")
        form.addWidget(self.fiyat_e, 4, 1)

        form.addWidget(lbl(tr("form_notlar")), 5, 0)
        self.notlar_e = QLineEdit("")
        form.addWidget(self.notlar_e, 5, 1)

        layout.addLayout(form)

        self.hata_lbl = QLabel("")
        self.hata_lbl.setStyleSheet(
            f"color: {RENKLER['danger']}; font-size: 8pt; margin-top: 8px;")
        self.hata_lbl.setWordWrap(True)
        layout.addWidget(self.hata_lbl)

        layout.addSpacing(8)
        kaydet_btn = qt_btn(self, tr("btn_kaydet"), self._kaydet, RENKLER["accent"])
        kaydet_btn.setFixedHeight(36)
        layout.addWidget(kaydet_btn)

    def _cinsi_sec(self, val):
        if val.startswith("───"):
            self.cinsi_cb.blockSignals(True)
            self.cinsi_cb.setCurrentText(PROFIL_STANDARTLARI[0])
            self.cinsi_cb.blockSignals(False)

    def _kaydet(self):
        kayit = {
            "cinsi":     self.cinsi_cb.currentText(),
            "stok_boyu": self.stok_boyu_e.text(),
            "adet":      self.adet_e.text(),
            "kalite":    self.kalite_cb.currentText().strip(),
            "fiyat_m":   self.fiyat_e.text(),
            "notlar":    self.notlar_e.text(),
        }
        hatalar = self._ctrl.stok_ekle(kayit, undo_stack=self.app._undo_stack)
        if hatalar and not self._uyari_goruldu:
            self.hata_lbl.setText("\n".join(hatalar))
            sadece_uyari = all(h.startswith("⚠") for h in hatalar)
            if sadece_uyari: self._uyari_goruldu = True
            return
        self.accept()
