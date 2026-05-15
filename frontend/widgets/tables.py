"""
frontend/widgets/tables.py — Tablo Widget Fabrikaları
======================================================
Standart tablo, hücre fabrikaları, ComboDelegate ve stok durumu badge.
"""

from PySide6.QtWidgets import (
    QTableWidget, QTableWidgetItem, QHeaderView, QTableView,
    QAbstractItemView, QStyledItemDelegate, QComboBox,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QBrush, QFont

from backend.config import RENKLER
from frontend.widgets.styles import TABLE_STYLE


def stok_durumu_badge(adet: int) -> QTableWidgetItem:
    """Adet değerine göre renklendirilmiş tablo hücresi."""
    item = QTableWidgetItem(str(adet))
    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignVCenter)
    if adet == 0:
        item.setForeground(QBrush(QColor("#e05252")))
        item.setBackground(QBrush(QColor("#2a0a0a")))
    elif adet <= 3:
        item.setForeground(QBrush(QColor("#f97316")))
        item.setBackground(QBrush(QColor("#2a1508")))
    else:
        item.setForeground(QBrush(QColor("#34d399")))
        item.setBackground(QBrush(QColor("#062018")))
    return item

def qt_table_view(parent, editable: bool = True) -> QTableView:
    """Tema stilinde standart tablo view widgeti (MVC için)."""
    tbl = QTableView(parent)
    tbl.setAlternatingRowColors(True)
    tbl.setShowGrid(True)
    tbl.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    tbl.verticalHeader().setVisible(False)
    tbl.horizontalHeader().setHighlightSections(False)
    tbl.setStyleSheet(TABLE_STYLE)
    tbl.setFont(QFont("Segoe UI", 9))
    tbl.verticalHeader().setDefaultSectionSize(30)
    tbl.setFrameShape(QTableView.Shape.NoFrame)
    tbl.horizontalHeader().setStretchLastSection(True)
    if not editable:
        tbl.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    return tbl


def qt_table(parent, columns: list,
             col_widths: list = None,
             editable: bool = True) -> QTableWidget:
    """Tema stilinde standart tablo widgeti."""
    tbl = QTableWidget(parent)
    tbl.setColumnCount(len(columns))
    tbl.setHorizontalHeaderLabels(columns)
    tbl.setAlternatingRowColors(True)
    tbl.setShowGrid(True)
    tbl.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    tbl.verticalHeader().setVisible(False)
    tbl.horizontalHeader().setHighlightSections(False)
    tbl.setStyleSheet(TABLE_STYLE)
    tbl.setFont(QFont("Segoe UI", 9))
    tbl.verticalHeader().setDefaultSectionSize(30)
    tbl.setFrameShape(QTableWidget.Shape.NoFrame)
    if col_widths:
        for i, w in enumerate(col_widths):
            tbl.setColumnWidth(i, w)
    else:
        tbl.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    tbl.horizontalHeader().setStretchLastSection(True)
    if not editable:
        tbl.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    return tbl


def table_item(value, center: bool = True,
               editable: bool = True) -> QTableWidgetItem:
    """Standart tablo hücresi."""
    item = QTableWidgetItem(str(value) if value is not None else "")
    if center:
        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignVCenter)
    else:
        item.setTextAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
    if not editable:
        item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
    return item


class ComboDelegate(QStyledItemDelegate):
    """Tablo hücrelerinde açılır liste düzenleyici."""

    def __init__(self, parent, choices: list):
        super().__init__(parent)
        self._choices = choices

    def createEditor(self, parent, option, index):
        cb = QComboBox(parent)
        cb.addItems(self._choices)
        cb.setStyleSheet(f"""
            QComboBox {{
                background: {RENKLER['surface2']};
                color: {RENKLER['text']};
                border: 1px solid {RENKLER['accent']};
                padding: 2px 6px; font-size: 9pt;
            }}
            QComboBox QAbstractItemView {{
                background: {RENKLER['surface']};
                color: {RENKLER['text']};
                selection-background-color: {RENKLER['accent']};
            }}
        """)
        return cb

    def setEditorData(self, editor, index):
        val = index.data(Qt.ItemDataRole.DisplayRole)
        i   = editor.findText(val)
        if i >= 0:
            editor.setCurrentIndex(i)

    def setModelData(self, editor, model, index):
        model.setData(index, editor.currentText(), Qt.ItemDataRole.EditRole)
