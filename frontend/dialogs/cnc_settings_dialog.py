import json
import os
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QGroupBox, QSpinBox,
    QDoubleSpinBox, QMessageBox, QWidget, QTabWidget, QCheckBox, QScrollArea
)
from PySide6.QtCore import Qt
from backend.config import RENKLER, APP_CONFIG_FILE
from backend.veri import load_app_config, save_app_config

_DEFAULT_DRILLING_SYSTEMS = {
    "1": {"name": "Sistem 1", "surfaces": ["v"],       "tool_lib": {}},
    "2": {"name": "Sistem 2", "surfaces": ["o", "u"],  "tool_lib": {}},
    "3": {"name": "Sistem 3", "surfaces": ["h"],       "tool_lib": {}},
}

_GRP_STYLE_TMPL = (
    f"QGroupBox {{ border: 1px solid {RENKLER.get('border', '#212631')}; border-radius: 6px;"
    f" margin-top: 10px; padding: 15px; }}"
    f"QGroupBox::title {{ subcontrol-origin: margin; left: 10px; padding: 0 3px;"
    f" color: {RENKLER.get('accent2', '#60a5fa')}; }}"
)
_TBL_STYLE = (
    f"QTableWidget {{ background: {RENKLER.get('surface', '#12151c')};"
    f" color: {RENKLER.get('text', '#e8edf5')};"
    f" border: 1px solid {RENKLER.get('border', '#212631')}; gridline-color: {RENKLER.get('border', '#212631')}; }}"
    f"QHeaderView::section {{ background: {RENKLER.get('surface2', '#1b1e28')};"
    f" color: {RENKLER.get('text2', '#6b82a0')}; border: none; padding: 4px; font-size: 8pt; }}"
    f"QTableWidget::item {{ padding: 3px; font-size: 8pt; }}"
)
_BTN_STYLE = f"background: {RENKLER.get('surface2', '#1b1e28')}; padding: 5px; border-radius: 4px;"
_LE_STYLE = (
    f"QLineEdit {{ background: {RENKLER.get('bg', '#090a0f')}; color: {RENKLER.get('text', 'white')};"
    f" border: 1px solid {RENKLER.get('border', '#212631')}; border-radius: 4px; padding: 3px 6px; }}"
)
_CB_STYLE = (
    f"QCheckBox {{ color: {RENKLER.get('text2', '#6b82a0')}; font-size: 8pt; spacing: 4px; }}"
    f"QCheckBox::indicator {{ width: 13px; height: 13px; border: 1px solid {RENKLER.get('border', '#212631')};"
    f" border-radius: 3px; background: {RENKLER.get('bg', '#090a0f')}; }}"
    f"QCheckBox::indicator:checked {{ background: {RENKLER.get('accent', '#3b82f6')}; }}"
)


class CNCSettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Akyapak CNC (.PRG) Dışa Aktarım Ayarları")
        self.resize(520, 820)
        self.setStyleSheet(f"background: {RENKLER.get('bg', '#090a0f')}; color: {RENKLER.get('text', 'white')};")

        self.config = load_app_config()
        self.cnc_config = self.config.get("cnc_settings", {
            "start_prefix": 188,
            "start_id": 9911,
            "safe_z": 20.0,
            "return_z": 350.0,
            "initial_waste": 50.0,
            "c_pos_offset": 1963.5,
            "breakthrough": 5.0,
            "tool_lib": {},
            "drilling_systems": _DEFAULT_DRILLING_SYSTEMS,
        })
        self._sistem_tabs: dict[str, dict] = {}
        self._build_ui()

    def _build_ui(self):
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; }")
        container = QWidget()
        scroll.setWidget(container)
        layout = QVBoxLayout(container)
        layout.setSpacing(10)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)

        # 1. Genel Ayarlar
        grp_genel = QGroupBox("Genel Makine ve İş Ayarları")
        grp_genel.setStyleSheet(_GRP_STYLE_TMPL)
        lay_genel = QVBoxLayout(grp_genel)

        def row(label_text, widget):
            h = QHBoxLayout()
            lbl = QLabel(label_text)
            h.addWidget(lbl); h.addStretch(); h.addWidget(widget)
            return h

        self.sp_prefix = QSpinBox(); self.sp_prefix.setRange(1, 999)
        self.sp_prefix.setValue(self.cnc_config.get("start_prefix", 188))
        lay_genel.addLayout(row("Başlangıç Dosya Öneki (Prefix):", self.sp_prefix))

        self.sp_id = QSpinBox(); self.sp_id.setRange(1, 99999)
        self.sp_id.setValue(self.cnc_config.get("start_id", 9911))
        lay_genel.addLayout(row("Başlangıç CNC İş ID:", self.sp_id))

        self.sp_safe_z = QDoubleSpinBox(); self.sp_safe_z.setRange(0, 1000)
        self.sp_safe_z.setValue(self.cnc_config.get("safe_z", 20.0))
        lay_genel.addLayout(row("Güvenli Z Mesafesi (Geçiş):", self.sp_safe_z))

        self.sp_ret_z = QDoubleSpinBox(); self.sp_ret_z.setRange(0, 1000)
        self.sp_ret_z.setValue(self.cnc_config.get("return_z", 350.0))
        lay_genel.addLayout(row("Z Dönüş Boyu (Bitiş):", self.sp_ret_z))

        self.sp_break = QDoubleSpinBox(); self.sp_break.setRange(0, 50)
        self.sp_break.setValue(self.cnc_config.get("breakthrough", 5.0))
        lay_genel.addLayout(row("Matkap Patlatma Payı (mm):", self.sp_break))

        self.sp_initial_waste = QDoubleSpinBox(); self.sp_initial_waste.setRange(0, 200); self.sp_initial_waste.setDecimals(1)
        self.sp_initial_waste.setValue(self.cnc_config.get("initial_waste", 50.0))
        lay_genel.addLayout(row("İlk Fire Kesim Boyu (mm):", self.sp_initial_waste))

        self.sp_c_pos_offset = QDoubleSpinBox(); self.sp_c_pos_offset.setRange(0, 99999); self.sp_c_pos_offset.setDecimals(1)
        self.sp_c_pos_offset.setValue(self.cnc_config.get("c_pos_offset", 1963.5))
        lay_genel.addLayout(row("C-Pos Makine Ofseti (mm):", self.sp_c_pos_offset))
        layout.addWidget(grp_genel)

        # 2. Delgi Sistemleri
        grp_drill = QGroupBox("Delgi Sistemleri")
        grp_drill.setStyleSheet(_GRP_STYLE_TMPL)
        lay_drill = QVBoxLayout(grp_drill)

        self._dlg_tab_widget = QTabWidget()
        self._dlg_tab_widget.setFixedHeight(240)
        self._dlg_tab_widget.setStyleSheet(
            f"QTabWidget::pane {{ border: 1px solid {RENKLER.get('border','#212631')}; border-radius: 4px; }}"
            f"QTabBar::tab {{ background: {RENKLER.get('surface2','#1b1e28')}; color: {RENKLER.get('text2','#6b82a0')};"
            f"  border: 1px solid {RENKLER.get('border','#212631')}; border-bottom: none;"
            f"  padding: 4px 10px; font-size: 8pt; border-top-left-radius: 4px; border-top-right-radius: 4px; }}"
            f"QTabBar::tab:selected {{ background: {RENKLER.get('bg','#090a0f')}; color: {RENKLER.get('accent2','#60a5fa')}; }}"
        )
        lay_drill.addWidget(self._dlg_tab_widget)

        drill_btns = QHBoxLayout()
        btn_add_sys = QPushButton("+ Sistem Ekle"); btn_add_sys.setStyleSheet(_BTN_STYLE)
        btn_del_sys = QPushButton("− Sistem Sil");  btn_del_sys.setStyleSheet(_BTN_STYLE)
        btn_add_sys.clicked.connect(self._dlg_add_sistem)
        btn_del_sys.clicked.connect(self._dlg_remove_sistem)
        drill_btns.addWidget(btn_add_sys); drill_btns.addWidget(btn_del_sys); drill_btns.addStretch()
        lay_drill.addLayout(drill_btns)
        layout.addWidget(grp_drill)

        self._load_drilling_systems()

        # 3. Butonlar
        lay_bot = QHBoxLayout()
        btn_save_def = QPushButton("Varsayılan Olarak Kaydet")
        btn_save_def.clicked.connect(self._save_defaults)
        btn_save_def.setStyleSheet(_BTN_STYLE)

        btn_export = QPushButton("▶ Dışa Aktar")
        btn_export.clicked.connect(self.accept)
        btn_export.setStyleSheet(f"background: {RENKLER.get('success', '#10b981')}; color: white; font-weight: bold; padding: 8px 16px; border-radius: 4px;")

        lay_bot.addWidget(btn_save_def); lay_bot.addStretch(); lay_bot.addWidget(btn_export)
        layout.addLayout(lay_bot)

    # ── Delgi Sistem Sekme Yönetimi ─────────────────────────────────────
    def _make_sistem_tab_widget(self, sys_id: str, sys_cfg: dict):
        """Bir sistem için sekme widget'ı oluşturur, (widget, refs_dict) döndürür."""
        w = QWidget()
        lay = QVBoxLayout(w); lay.setContentsMargins(8, 6, 8, 6); lay.setSpacing(5)

        # Sistem adı
        name_row = QHBoxLayout(); name_row.setSpacing(6)
        name_lbl = QLabel("Sistem Adı:"); name_lbl.setStyleSheet(f"color: {RENKLER.get('text2','#6b82a0')}; font-size: 8pt;")
        name_edit = QLineEdit(sys_cfg.get("name", f"Sistem {sys_id}")); name_edit.setStyleSheet(_LE_STYLE)
        name_row.addWidget(name_lbl); name_row.addWidget(name_edit, 1)
        lay.addLayout(name_row)

        # Yüzey atamaları
        surf_row = QHBoxLayout(); surf_row.setSpacing(8)
        surfs = sys_cfg.get("surfaces", [])
        cb_v = QCheckBox("Gövde (v)");       cb_v.setChecked("v" in surfs); cb_v.setStyleSheet(_CB_STYLE)
        cb_o = QCheckBox("Üst Flanş (o)");   cb_o.setChecked("o" in surfs); cb_o.setStyleSheet(_CB_STYLE)
        cb_u = QCheckBox("Alt Flanş (u)");   cb_u.setChecked("u" in surfs); cb_u.setStyleSheet(_CB_STYLE)
        cb_h = QCheckBox("Arka (h)");         cb_h.setChecked("h" in surfs); cb_h.setStyleSheet(_CB_STYLE)
        for cb in [cb_v, cb_o, cb_u, cb_h]: surf_row.addWidget(cb)
        surf_row.addStretch()
        lay.addLayout(surf_row)

        # Takım kütüphanesi
        tbl = QTableWidget(); tbl.setColumnCount(5)
        tbl.setHorizontalHeaderLabels(["Çap (mm)", "Takım No (T)", "Devir (S)", "İlerleme (F)", "Z Derinliği (mm)"])
        tbl.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        tbl.setFixedHeight(80); tbl.setStyleSheet(_TBL_STYLE)
        for cap, vals in sys_cfg.get("tool_lib", {}).items():
            r = tbl.rowCount(); tbl.insertRow(r)
            for ci, v in enumerate([cap, vals.get("t",""), vals.get("s",""), vals.get("f",""), vals.get("z","")]):
                item = QTableWidgetItem(str(v))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                tbl.setItem(r, ci, item)
        lay.addWidget(tbl)

        tbl_btns = QHBoxLayout(); tbl_btns.setSpacing(4)
        btn_add_t = QPushButton("+ Satır Ekle"); btn_add_t.setStyleSheet(_BTN_STYLE)
        btn_del_t = QPushButton("- Satır Sil");  btn_del_t.setStyleSheet(_BTN_STYLE)
        btn_add_t.clicked.connect(lambda: self._dlg_add_tool_row(tbl))
        btn_del_t.clicked.connect(lambda: self._dlg_del_tool_row(tbl))
        tbl_btns.addWidget(btn_add_t); tbl_btns.addWidget(btn_del_t); tbl_btns.addStretch()
        lay.addLayout(tbl_btns)

        idx_ref = [None]
        def _on_name_change(txt, _iref=idx_ref, _sid=sys_id):
            if _iref[0] is not None:
                self._dlg_tab_widget.setTabText(_iref[0], txt or f"Sistem {_sid}")
        name_edit.textChanged.connect(_on_name_change)

        refs = {"name_edit": name_edit, "cb_v": cb_v, "cb_o": cb_o, "cb_u": cb_u, "cb_h": cb_h,
                "tool_table": tbl, "idx_ref": idx_ref}
        return w, refs

    def _load_drilling_systems(self):
        self._dlg_tab_widget.clear()
        self._sistem_tabs.clear()
        drill_sys = self.cnc_config.get("drilling_systems", _DEFAULT_DRILLING_SYSTEMS)
        if not drill_sys and self.cnc_config.get("tool_lib"):
            drill_sys = {
                "1": {"name": "Sistem 1", "surfaces": ["v"],      "tool_lib": self.cnc_config.get("tool_lib", {})},
                "2": {"name": "Sistem 2", "surfaces": ["o", "u"], "tool_lib": {}},
                "3": {"name": "Sistem 3", "surfaces": ["h"],      "tool_lib": {}},
            }
        for sys_id in sorted(drill_sys.keys()):
            self._dlg_add_sistem_tab(sys_id, drill_sys[sys_id])

    def _dlg_add_sistem_tab(self, sys_id: str, sys_cfg: dict):
        widget, refs = self._make_sistem_tab_widget(sys_id, sys_cfg)
        idx = self._dlg_tab_widget.addTab(widget, sys_cfg.get("name", f"Sistem {sys_id}"))
        refs["idx_ref"][0] = idx
        self._sistem_tabs[sys_id] = refs

    def _dlg_add_sistem(self):
        new_id = str(max((int(k) for k in self._sistem_tabs.keys()), default=0) + 1)
        self._dlg_add_sistem_tab(new_id, {"name": f"Sistem {new_id}", "surfaces": [], "tool_lib": {}})
        self._dlg_tab_widget.setCurrentIndex(self._dlg_tab_widget.count() - 1)

    def _dlg_remove_sistem(self):
        if self._dlg_tab_widget.count() <= 1:
            return
        idx = self._dlg_tab_widget.currentIndex()
        sys_id = list(self._sistem_tabs.keys())[idx]
        self._dlg_tab_widget.removeTab(idx)
        del self._sistem_tabs[sys_id]
        for i, (_, refs) in enumerate(self._sistem_tabs.items()):
            refs["idx_ref"][0] = i

    def _dlg_add_tool_row(self, tbl: QTableWidget):
        r = tbl.rowCount(); tbl.insertRow(r)
        for ci in range(5):
            item = QTableWidgetItem("")
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            tbl.setItem(r, ci, item)

    def _dlg_del_tool_row(self, tbl: QTableWidget):
        for r in sorted([i.row() for i in tbl.selectedItems()], reverse=True):
            tbl.removeRow(r)

    # ── Ayarlar okuma / kaydetme ─────────────────────────────────────────
    def _get_current_settings(self):
        drilling_systems = {}
        for sys_id, refs in self._sistem_tabs.items():
            surfaces = [c for c, cb in [("v", refs["cb_v"]), ("o", refs["cb_o"]),
                                         ("u", refs["cb_u"]), ("h", refs["cb_h"])]
                        if cb.isChecked()]
            tool_lib = {}
            tbl = refs["tool_table"]
            for r in range(tbl.rowCount()):
                cap_item = tbl.item(r, 0)
                if not cap_item or not cap_item.text().strip():
                    continue
                try:
                    cap = str(float(cap_item.text().strip()))
                    t = int(tbl.item(r, 1).text() or 1)
                    s = int(tbl.item(r, 2).text() or 1550)
                    f = int(tbl.item(r, 3).text() or 450)
                    z_item = tbl.item(r, 4)
                    z_text = z_item.text().strip() if z_item else ""
                    entry = {"t": t, "s": s, "f": f}
                    if z_text:
                        entry["z"] = float(z_text)
                    tool_lib[cap] = entry
                except Exception:
                    pass
            drilling_systems[sys_id] = {
                "name": refs["name_edit"].text().strip() or f"Sistem {sys_id}",
                "surfaces": surfaces,
                "tool_lib": tool_lib,
            }
        all_libs: dict = {}
        for sd in drilling_systems.values():
            all_libs.update(sd["tool_lib"])
        return {
            "start_prefix":     self.sp_prefix.value(),
            "start_id":         self.sp_id.value(),
            "safe_z":           self.sp_safe_z.value(),
            "return_z":         self.sp_ret_z.value(),
            "initial_waste":    self.sp_initial_waste.value(),
            "c_pos_offset":     self.sp_c_pos_offset.value(),
            "breakthrough":     self.sp_break.value(),
            "tool_lib":         all_libs,
            "drilling_systems": drilling_systems,
        }

    def _save_defaults(self):
        self.cnc_config = self._get_current_settings()
        self.config["cnc_settings"] = self.cnc_config
        save_app_config(self.config)
        QMessageBox.information(self, "Başarılı", "CNC ayarları varsayılan olarak kaydedildi.")

    def get_settings(self):
        return self._get_current_settings()
