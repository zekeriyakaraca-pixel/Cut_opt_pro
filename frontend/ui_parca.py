"""
qt_parca.py — PySide6 Parça Listesi sayfası  (v2)
"""
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QComboBox, QDialog,
    QMessageBox, QFileDialog, QAbstractItemView,
    QTableWidgetItem, QFrame, QGridLayout
)
from PySide6.QtCore import Qt, QAbstractTableModel, Signal, QModelIndex, QTimer
from PySide6.QtGui import QFont

from backend.config import RENKLER, PROFIL_STANDARTLARI, profil_listesi_gruplu
from backend.dogrula import GECERLI_KALITELER
from backend.i18n import tr
from frontend.dialogs.license_guard import check_feature, check_limit
from controllers.parca_controller import ParcaController
from frontend.widgets import qt_btn, qt_icon_btn, qt_action_btn, qt_table_view, ComboDelegate, toast
from frontend.widgets.search_bar import SearchBar
from frontend.state.signals import get_signals
from backend.excel_io import get_xlsx_sheets

class _ParcaTableModel(QAbstractTableModel):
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
        real_i, p = self.goster[row]

        if role == Qt.ItemDataRole.DisplayRole or role == Qt.ItemDataRole.EditRole:
            if col == 0: return p["poz"]
            elif col == 1: return p["cinsi"]
            elif col == 2: return str(p["uzunluk"])
            elif col == 3: return str(p["adet"])
            elif col == 4: return p.get("kalite", "S235JR")
            elif col == 5: return p.get("aciklama", "")

        elif role == Qt.ItemDataRole.UserRole:
            return real_i

        elif role == Qt.ItemDataRole.TextAlignmentRole:
            return int(Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignVCenter)

    def flags(self, index):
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


class ParcaPage(QWidget):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self._ctrl = ParcaController(app.data)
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

        # Başlık
        self._baslik_lbl = QLabel(f"📋  {tr('parca_listesi')}")
        self._baslik_lbl.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        self._baslik_lbl.setStyleSheet(f"color: {RENKLER['text']};")
        layout.addWidget(self._baslik_lbl)

        # Toolbar
        toolbar = QHBoxLayout()
        toolbar.setSpacing(6)
        self._toolbar_btn_specs = [
            ("btn_excel_yukle", self.excel_yukle, RENKLER["accent"]),
            ("btn_nc1_aktar",   self.nc1_yukle,   RENKLER["orange"]),
            ("btn_nc1_klasor",  self.nc1_klasor_yukle, RENKLER["surface2"]),
            ("btn_manuel_ekle", self.ekle_dialog, RENKLER["surface2"]),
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
                                        tooltip="Tüm parça listesini temizle"))
        layout.addLayout(toolbar)

        # Arama ve Filtreler (SearchBar widget)
        self.search_bar = SearchBar(profil_listesi=[])
        self.search_bar.arama_degisti.connect(self._on_search_changed)
        layout.addWidget(self.search_bar)

        # Tablo
        cols       = [tr("tablo_poz"), tr("tablo_cinsi"), tr("tablo_uzunluk"), 
                      tr("tablo_adet"), tr("tablo_kalite"), tr("tablo_aciklama")]
        self.tree  = qt_table_view(self)
        self.model = _ParcaTableModel([], cols)
        self.tree.setModel(self.model)

        from PySide6.QtWidgets import QHeaderView
        header = self.tree.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)
        self.tree.setEditTriggers(
            QAbstractItemView.EditTrigger.DoubleClicked |
            QAbstractItemView.EditTrigger.SelectedClicked)
        
        self.model.itemChanged.connect(self._on_item_changed)
        self._profil_delegate = ComboDelegate(self.tree, profil_listesi_gruplu())
        self._kalite_delegate = ComboDelegate(self.tree, sorted(GECERLI_KALITELER))
        self.tree.setItemDelegateForColumn(1, self._profil_delegate)
        self.tree.setItemDelegateForColumn(4, self._kalite_delegate)
        layout.addWidget(self.tree)

        self.ozet_lbl = QLabel("")
        self.ozet_lbl.setStyleSheet(f"color: {RENKLER['text2']}; font-size: 9pt;")
        layout.addWidget(self.ozet_lbl)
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
        drop_lbl = QLabel(tr("drop_excel"))
        drop_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        drop_lbl.setStyleSheet(f"color: {RENKLER['accent2']}; font-size: 24pt; font-weight: bold; background: transparent; border: none;")
        overlay_layout.addWidget(drop_lbl)
        self.drop_overlay.hide()
        self.setAcceptDrops(True)

    def refresh(self):
        self._ctrl = ParcaController(self.app.data)
        self._editing = True

        # Profil listesini güncelle (SearchBar için)
        profiller = self._ctrl.profil_listesi()
        self.search_bar.update_profil_listesi(profiller)

        # SearchBar'dan filtreleri al
        arama_text = self.search_bar.get_text()
        filtreler = self.search_bar.get_filters()

        # Controller'dan veriyi çek
        goster = self._ctrl.parca_listesi_al(
            profil_filtre=filtreler["profil_filtre"],
            arama=arama_text,
            siralama=filtreler["siralama"],
            siralama_yon=filtreler["siralama_yon"]
        )
        
        self.model.update_data(goster)

        toplam = sum(p["adet"] for _, p in goster)
        self.ozet_lbl.setText(tr("ozet_parca", kayit=len(goster), toplam=toplam))
        self._editing = False

    def _on_item_changed(self, tup, col, yeni):
        if self._editing: return
        real_i, kayit = tup
        col_map = ["poz","cinsi","uzunluk","adet","kalite","aciklama"]
        key     = col_map[col]
        def _uyari(mesaj): QMessageBox.warning(self, "Uyarı", mesaj)
        hata = self._ctrl.parca_guncelle(real_i, key, yeni, uyari_callback=_uyari, undo_stack=self.app._undo_stack)
        if hata:
            QMessageBox.critical(self, "Düzenleme Hatası", hata)
        else:
            toast(self, f"{key} {tr('msg_guncellendi_basit')}", "success")
        self.refresh()

    def _on_search_changed(self, text: str, filters: dict):
        """SearchBar'dan arama/filtre değiştiğinde debounce ile yeniler."""
        self._search_timer.start()   # önceki zamanlayıcıyı sıfırlayarak 300ms bekle

    def excel_yukle(self):
        # Artık Trial kullanıcıları da butonla yükleyebiliyor (limitli)
        # Sadece lisansın hiç olmaması durumu check_feature ile engellenebilir 
        # ama burada genel bir 'batch_import' yetkisi kontrolü yeterli.
        if not check_feature(self, self.app, "batch_import"):
            return

        dosya, _ = QFileDialog.getOpenFileName(
            self, tr("dlg_excel_sec"), "", "Excel (*.xlsx);;Tümü (*.*)")
        if not dosya: return
        
        # Sayfa Seçimi
        sayfalar = get_xlsx_sheets(dosya)
        secilen_sayfa = None
        if len(sayfalar) > 1:
            dlg = SheetSelectionDialog(self, sayfalar)
            if dlg.exec() == QDialog.DialogCode.Accepted:
                secilen_sayfa = dlg.selected_sheet
            else:
                return # İptal edildi
        elif len(sayfalar) == 1:
            secilen_sayfa = sayfalar[0]

        self._process_excel(dosya, secilen_sayfa)

    def nc1_yukle(self):
        """Dosya diyaloğu ile tek veya çoklu NC1 içe aktarımı."""
        if not check_feature(self, self.app, "batch_import"):
            return
        dosyalar, _ = QFileDialog.getOpenFileNames(
            self, tr("dlg_nc1_sec"), "",
            "NC1/DSTV (*.nc1 *.NC1);;Tümü (*.*)")
        if not dosyalar:
            return
        self._process_nc1(dosyalar)

    def nc1_klasor_yukle(self):
        """Klasör seçerek toplu NC1 içe aktarımı."""
        if not check_feature(self, self.app, "batch_import"):
            return
        klasor = QFileDialog.getExistingDirectory(self, tr("dlg_nc1_klasor_sec"))
        if not klasor:
            return
        # Windows'ta dosya sistemi büyük/küçük harf duyarsız:
        # glob('*.nc1') zaten *.NC1 dosyalarını da buluyor.
        # Tekrarı önlemek için resolved path ile set kullan.
        bulunan = {p.resolve(): p for p in Path(klasor).glob("*")
                   if p.suffix.lower() == ".nc1"}
        dosyalar = [str(p) for p in sorted(bulunan.values())]
        if not dosyalar:
            QMessageBox.information(self, tr("msg_bilgi"), "Klasörde .nc1 dosyası bulunamadı.")
            return
        self._process_nc1(dosyalar)

    def _process_nc1(self, dosyalar: list):
        """NC1 dosya listesini controller üzerinden işler."""
        # Savunmacı tekrar önleme: aynı dosya farklı path yazımıyla gelebilir
        tekrarsiz = list({Path(d).resolve(): d for d in dosyalar}.values())
        if len(tekrarsiz) < len(dosyalar):
            from backend.log import log
            log.warning(f"NC1 yükleme: {len(dosyalar) - len(tekrarsiz)} tekrarlı dosya elendi.")
        dosyalar = tekrarsiz
        try:
            res = getattr(self.app, "_license_result", None)
            max_p = -1
            if res:
                max_p = res.ozellikler.get("max_parca", -1)

            n, d, hatalar = self._ctrl.nc1_yukle(dosyalar, max_total=max_p)

            limit_uyarisi = next((h for h in hatalar if h.startswith("limit:")), None)
            diger_hatalar = [h for h in hatalar if not h.startswith("limit:")]

            if diger_hatalar:
                QMessageBox.warning(self, tr("msg_uyari"), "\n".join(diger_hatalar))
            if limit_uyarisi:
                QMessageBox.information(self, "Lisans Sınırı",
                                        limit_uyarisi.replace("limit:", ""))
            if n > 0:
                self.refresh()
                toast(self, tr("msg_nc1_yuklendi", n=n, d=d), "success")
            elif not hatalar:
                toast(self, "NC1 dosyaları boş veya okunamadı.", "warning")
        except Exception as e:
            QMessageBox.critical(self, tr("msg_hata"), str(e))

    def _process_excel(self, dosya, sheet_name=None):
        try:
            # Plan/Limit bilgisini al
            res = getattr(self.app, "_license_result", None)
            max_p = -1
            if res:
                max_p = res.ozellikler.get("max_parca", -1)

            n, hatalar = self._ctrl.excel_yukle(dosya, sheet_name=sheet_name, max_total=max_p)
            
            # Lisans sınırı uyarısı var mı?
            limit_uyarisi = next((h for h in hatalar if h.startswith("limit:")), None)
            diger_hatalar = [h for h in hatalar if not h.startswith("limit:")]

            if diger_hatalar:
                QMessageBox.warning(self, tr("msg_uyari"), "\n".join(diger_hatalar))
            
            if limit_uyarisi:
                msg = limit_uyarisi.replace("limit:", "")
                QMessageBox.information(self, "Lisans Sınırı", msg)

            if n > 0:
                self.refresh()
                toast(self, tr("msg_n_kayit_eklendi", n=n), "success")
        except Exception as e:
            QMessageBox.critical(self, tr("msg_hata"), str(e))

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
                if path.endswith('.xlsx') or path.endswith('.nc1'):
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
        
        # Sürükle-bırak kontrolü (Güvenlik için burada da tekrar et)
        if not check_feature(self, self.app, "drag_drop"):
            return

        urls = event.mimeData().urls()
        if urls:
            path = urls[0].toLocalFile()
            if path.lower().endswith('.xlsx'):
                # Sürükle-bırak için de sayfa seçimi ekle
                sayfalar = get_xlsx_sheets(path)
                secilen = None
                if len(sayfalar) > 1:
                    dlg = SheetSelectionDialog(self, sayfalar)
                    if dlg.exec() == QDialog.DialogCode.Accepted:
                        secilen = dlg.selected_sheet
                    else: return
                elif len(sayfalar) == 1:
                    secilen = sayfalar[0]
                self._process_excel(path, secilen)
            elif path.lower().endswith('.nc1'):
                self._process_nc1([path])

    def ekle_dialog(self):
        dlg = _ParcaEkleDlg(self, self.app, self._ctrl)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.refresh()
            toast(self, tr("msg_parca_eklendi"), "success")

    def sil(self):
        secili = self.tree.selectionModel().selectedRows()
        if not secili:
            QMessageBox.warning(self, tr("msg_uyari"), tr("msg_satir_sec")); return
        if QMessageBox.question(self, tr("msg_onay"), tr("msg_silme_onay", n=len(secili))
                ) != QMessageBox.StandardButton.Yes: return
        idxs = sorted(set(self.model.get_real_i(r.row()) for r in secili), reverse=True)
        n = self._ctrl.parca_sil(idxs, undo_stack=self.app._undo_stack)
        self.refresh()
        toast(self, tr("msg_n_parca_silindi", n=n), "warning")

    def temizle(self):
        if not self.app.data["parcalar"]:
            QMessageBox.information(self, tr("msg_bilgi"), tr("msg_parca_listesi_bos")); return
        if QMessageBox.question(self, tr("msg_onay"), tr("msg_parca_sil_onay")
                ) != QMessageBox.StandardButton.Yes: return
        self._ctrl.parca_temizle()
        self.refresh()
        toast(self, tr("msg_parca_listesi_temizlendi"), "warning")
    def retranslate(self):
        """Dil değiştiğinde başlık ve butonları anlık günceller."""
        self._baslik_lbl.setText(f"📋  {tr('parca_listesi')}")
        for btn, spec in zip(self._toolbar_btns, self._toolbar_btn_specs):
            btn.setText(tr(spec[0]))
        # Tablo başlıklarını güncelle
        yeni_cols = [tr("tablo_poz"), tr("tablo_cinsi"), tr("tablo_uzunluk"),
                     tr("tablo_adet"), tr("tablo_kalite"), tr("tablo_aciklama")]
        self.model.setHorHeaders(yeni_cols)


class SheetSelectionDialog(QDialog):
    """Excel sayfalarını listeleyen ve seçilmesini sağlayan dialog."""
    def __init__(self, parent, sheets):
        super().__init__(parent)
        self.sheets = sheets
        self.selected_sheet = None
        self.setWindowTitle("Sayfa Seçimi")
        self.setFixedWidth(300)
        self.setStyleSheet(f"background: {RENKLER['surface']};")
        self._build()

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        
        lbl = QLabel("Verinin bulunduğu sayfayı seçin:")
        lbl.setStyleSheet(f"color: {RENKLER['text']}; font-weight: bold; margin-bottom: 10px;")
        layout.addWidget(lbl)

        self.list_cb = QComboBox()
        self.list_cb.addItems(self.sheets)
        self.list_cb.setStyleSheet(f"padding: 8px; font-size: 10pt;")
        layout.addWidget(self.list_cb)

        layout.addSpacing(20)
        btn = qt_btn(self, "İçe Aktar", self._accept, RENKLER["accent"])
        btn.setFixedHeight(36)
        layout.addWidget(btn)

    def _accept(self):
        self.selected_sheet = self.list_cb.currentText()
        self.accept()


class _ParcaEkleDlg(QDialog):
    def __init__(self, parent, app, ctrl: "ParcaController"):
        super().__init__(parent)
        self.app   = app
        self._ctrl = ctrl
        self.setWindowTitle(tr("dlg_parca_ekle_baslik"))
        self.setFixedWidth(420)
        self.setStyleSheet(f"background: {RENKLER['surface']};")
        self._uyari_goruldu = False
        self._build()

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 16)
        layout.setSpacing(0)

        baslik = QLabel(tr("dlg_parca_ekle_yeni"))
        baslik.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        baslik.setStyleSheet(f"color: {RENKLER['text']};")
        layout.addWidget(baslik)

        ayrac = QFrame()
        ayrac.setFrameShape(QFrame.Shape.HLine)
        ayrac.setStyleSheet(f"color: {RENKLER['border']}; margin: 10px 0;")
        layout.addWidget(ayrac)

        form = QGridLayout()
        form.setVerticalSpacing(10); form.setHorizontalSpacing(14)

        def lbl(t):
            l = QLabel(t)
            l.setStyleSheet(f"color: {RENKLER['text']}; font-size: 10pt;")
            return l

        form.addWidget(lbl(tr("form_poz_no")), 0, 0)
        self.poz_e = QLineEdit(); form.addWidget(self.poz_e, 0, 1)

        form.addWidget(lbl(tr("form_profil_cinsi")), 1, 0)
        self.cinsi_cb = QComboBox()
        self.cinsi_cb.addItems(profil_listesi_gruplu())
        self.cinsi_cb.currentTextChanged.connect(self._cinsi_sec)
        form.addWidget(self.cinsi_cb, 1, 1)

        form.addWidget(lbl(tr("form_uzunluk")), 2, 0)
        self.uzunluk_e = QLineEdit(); form.addWidget(self.uzunluk_e, 2, 1)

        form.addWidget(lbl(tr("tablo_adet")), 3, 0)
        self.adet_e = QLineEdit("1"); form.addWidget(self.adet_e, 3, 1)

        self.kalite_cb = QComboBox()
        self.kalite_cb.addItems(sorted(GECERLI_KALITELER))
        self.kalite_cb.setEditable(True)
        form.addWidget(self.kalite_cb, 4, 1)

        form.addWidget(lbl(tr("tablo_aciklama")), 5, 0)
        self.aciklama_e = QLineEdit(); form.addWidget(self.aciklama_e, 5, 1)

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
        if not check_limit(self, self.app, "max_parca", len(self.app.data.get("parcalar", []))):
            return
        kayit = {
            "poz":     self.poz_e.text().strip(),
            "cinsi":   self.cinsi_cb.currentText(),
            "uzunluk": self.uzunluk_e.text().strip(),
            "adet":    self.adet_e.text().strip(),
            "kalite":  self.kalite_cb.currentText().strip(),
            "aciklama": self.aciklama_e.text().strip(),
        }
        hatalar = self._ctrl.parca_ekle(kayit, undo_stack=self.app._undo_stack)
        if hatalar and not self._uyari_goruldu:
            self.hata_lbl.setText("\n".join(hatalar))
            if all(h.startswith("⚠") for h in hatalar):
                self._uyari_goruldu = True
            return
        self.accept()
