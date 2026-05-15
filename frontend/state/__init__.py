"""
frontend/state/ — UI Durum Yönetimi
=====================================
Merkezi uygulama durumu ve sinyal hub'ı.

Kullanım:
    from frontend.state import AppState, AppSignals, get_signals

    state = AppState()
    sigs  = get_signals()
    sigs.stok_degisti.connect(sayfa.refresh)
    sigs.stok_degisti.emit()
"""

from frontend.state.app_state import AppState
from frontend.state.signals import AppSignals, get_signals, reset_signals

__all__ = [
    "AppState",
    "AppSignals",
    "get_signals",
    "reset_signals",
]
