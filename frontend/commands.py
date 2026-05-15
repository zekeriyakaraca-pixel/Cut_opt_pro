"""
frontend/commands.py — QUndoCommand Subclass'ları (Qt içerir)
=============================================================
Her stok/parça değişikliği için undo/redo komutları.
Bu modül Qt içerir — backend/ katmanlarına import edilmemelidir.

Veri işleme mantığı:
  redo()  → değişikliği uygular + diski senkronize eder + sinyal emit eder
  undo()  → değişikliği geri alır + diski senkronize eder + sinyal emit eder

Kullanım (controller'dan):
    from frontend.commands import StokEkleCommand
    undo_stack.push(StokEkleCommand(data, yeni_kayit, get_signals()))
"""

from __future__ import annotations

import copy
from typing import TYPE_CHECKING

from PySide6.QtGui import QUndoCommand

from backend.log import log

if TYPE_CHECKING:
    from frontend.state.signals import AppSignals


# ─────────────────────────────────────────────
#  STOK KOMUTLARI
# ─────────────────────────────────────────────

class StokEkleCommand(QUndoCommand):
    """Stok ekleme — undo: eklenen kaydı siler."""

    def __init__(self, data: dict, kayit: dict, signals: "AppSignals"):
        super().__init__(f"Stok Ekle: {kayit.get('cinsi', '')} {kayit.get('stok_boyu', '')}mm")
        self._data    = data
        self._kayit   = copy.deepcopy(kayit)
        self._signals = signals
        self._insert_idx: int = -1

    def redo(self) -> None:
        self._insert_idx = len(self._data.get("stok", []))
        self._data["stok"].append(copy.deepcopy(self._kayit))
        self._signals.stok_degisti.emit()
        log.debug(f"[Redo] StokEkle: idx={self._insert_idx}")

    def undo(self) -> None:
        stok = self._data.get("stok", [])
        if 0 <= self._insert_idx < len(stok):
            del stok[self._insert_idx]
            self._signals.stok_degisti.emit()
            log.debug(f"[Undo] StokEkle: idx={self._insert_idx}")


class StokSilCommand(QUndoCommand):
    """Stok silme — undo: silinen kayıtları geri yükler."""

    def __init__(self, data: dict, idx_listesi: list[int], signals: "AppSignals"):
        super().__init__(f"Stok Sil: {len(idx_listesi)} kayıt")
        self._data    = data
        self._signals = signals
        # Silinecek kayıtları sıralı şekilde sakla
        stok = data.get("stok", [])
        self._removed: list[tuple[int, dict]] = [
            (i, copy.deepcopy(stok[i]))
            for i in sorted(set(idx_listesi))
            if 0 <= i < len(stok)
        ]

    def redo(self) -> None:
        stok = self._data.get("stok", [])
        for i, _ in reversed(self._removed):   # yüksek index'ten başla
            if 0 <= i < len(stok):
                del stok[i]
        self._signals.stok_degisti.emit()
        log.debug(f"[Redo] StokSil: {len(self._removed)} kayıt")

    def undo(self) -> None:
        stok = self._data.get("stok", [])
        for i, kayit in self._removed:          # düşük index'ten başla
            stok.insert(i, copy.deepcopy(kayit))
        self._signals.stok_degisti.emit()
        log.debug(f"[Undo] StokSil: {len(self._removed)} kayıt geri yüklendi")


class StokGuncelleCommand(QUndoCommand):
    """Tek alan güncelleme — undo: eski değeri geri yazar."""

    def __init__(self, data: dict, idx: int, alan: str,
                 eski_deger, yeni_deger, signals: "AppSignals"):
        super().__init__(f"Stok Güncelle: [{idx}].{alan}")
        self._data      = data
        self._idx       = idx
        self._alan      = alan
        self._eski      = copy.deepcopy(eski_deger)
        self._yeni      = copy.deepcopy(yeni_deger)
        self._signals   = signals

    def redo(self) -> None:
        stok = self._data.get("stok", [])
        if 0 <= self._idx < len(stok):
            stok[self._idx][self._alan] = copy.deepcopy(self._yeni)
            self._signals.stok_degisti.emit()
            log.debug(f"[Redo] StokGuncelle: [{self._idx}].{self._alan}={self._yeni}")

    def undo(self) -> None:
        stok = self._data.get("stok", [])
        if 0 <= self._idx < len(stok):
            stok[self._idx][self._alan] = copy.deepcopy(self._eski)
            self._signals.stok_degisti.emit()
            log.debug(f"[Undo] StokGuncelle: [{self._idx}].{self._alan}={self._eski}")


# ─────────────────────────────────────────────
#  PARÇA KOMUTLARI
# ─────────────────────────────────────────────

class ParcaEkleCommand(QUndoCommand):
    """Parça ekleme — undo: eklenen kaydı siler."""

    def __init__(self, data: dict, kayit: dict, signals: "AppSignals"):
        super().__init__(f"Parça Ekle: {kayit.get('cinsi', '')} {kayit.get('uzunluk', '')}mm poz={kayit.get('poz', '')}")
        self._data    = data
        self._kayit   = copy.deepcopy(kayit)
        self._signals = signals
        self._insert_idx: int = -1

    def redo(self) -> None:
        self._insert_idx = len(self._data.get("parcalar", []))
        self._data["parcalar"].append(copy.deepcopy(self._kayit))
        self._signals.parca_degisti.emit()
        log.debug(f"[Redo] ParcaEkle: idx={self._insert_idx}")

    def undo(self) -> None:
        parcalar = self._data.get("parcalar", [])
        if 0 <= self._insert_idx < len(parcalar):
            del parcalar[self._insert_idx]
            self._signals.parca_degisti.emit()
            log.debug(f"[Undo] ParcaEkle: idx={self._insert_idx}")


class ParcaSilCommand(QUndoCommand):
    """Parça silme — undo: silinen kayıtları geri yükler."""

    def __init__(self, data: dict, idx_listesi: list[int], signals: "AppSignals"):
        super().__init__(f"Parça Sil: {len(idx_listesi)} kayıt")
        self._data    = data
        self._signals = signals
        parcalar = data.get("parcalar", [])
        self._removed: list[tuple[int, dict]] = [
            (i, copy.deepcopy(parcalar[i]))
            for i in sorted(set(idx_listesi))
            if 0 <= i < len(parcalar)
        ]

    def redo(self) -> None:
        parcalar = self._data.get("parcalar", [])
        for i, _ in reversed(self._removed):
            if 0 <= i < len(parcalar):
                del parcalar[i]
        self._signals.parca_degisti.emit()
        log.debug(f"[Redo] ParcaSil: {len(self._removed)} kayıt")

    def undo(self) -> None:
        parcalar = self._data.get("parcalar", [])
        for i, kayit in self._removed:
            parcalar.insert(i, copy.deepcopy(kayit))
        self._signals.parca_degisti.emit()
        log.debug(f"[Undo] ParcaSil: {len(self._removed)} kayıt geri yüklendi")


class ParcaGuncelleCommand(QUndoCommand):
    """Parça alan güncelleme — undo: eski değeri geri yazar."""

    def __init__(self, data: dict, idx: int, alan: str,
                 eski_deger, yeni_deger, signals: "AppSignals"):
        super().__init__(f"Parça Güncelle: [{idx}].{alan}")
        self._data    = data
        self._idx     = idx
        self._alan    = alan
        self._eski    = copy.deepcopy(eski_deger)
        self._yeni    = copy.deepcopy(yeni_deger)
        self._signals = signals

    def redo(self) -> None:
        parcalar = self._data.get("parcalar", [])
        if 0 <= self._idx < len(parcalar):
            parcalar[self._idx][self._alan] = copy.deepcopy(self._yeni)
            self._signals.parca_degisti.emit()
            log.debug(f"[Redo] ParcaGuncelle: [{self._idx}].{self._alan}={self._yeni}")

    def undo(self) -> None:
        parcalar = self._data.get("parcalar", [])
        if 0 <= self._idx < len(parcalar):
            parcalar[self._idx][self._alan] = copy.deepcopy(self._eski)
            self._signals.parca_degisti.emit()
            log.debug(f"[Undo] ParcaGuncelle: [{self._idx}].{self._alan}={self._eski}")
