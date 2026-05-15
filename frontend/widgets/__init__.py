"""
frontend/widgets/ — CutOpt Pro Widget Kütüphanesi
==================================================
Modüler widget paketi. Tüm eski importlar geriye uyumlu çalışır.

Eski kullanım (hala çalışır):
    from frontend.widgets import qt_btn, qt_table, APP_STYLE

Yeni modüler kullanım:
    from frontend.widgets.buttons import qt_btn, qt_action_btn
    from frontend.widgets.tables import qt_table, qt_table_view, table_item, ComboDelegate
    from frontend.widgets.notifications import Toast, toast
    from frontend.widgets.selectors import StandartBoySecici
    from frontend.widgets.styles import APP_STYLE, RENKLER
"""

# ── Stil ve renkler ───────────────────────────────────────────────────────
from frontend.widgets.styles import (
    APP_STYLE,
    TABLE_STYLE,
    _TABLE_STYLE,          # eski isim — geriye uyumluluk
    _btn_hover,
)

# ── Butonlar ─────────────────────────────────────────────────────────────
from frontend.widgets.buttons import (
    qt_btn,
    qt_icon_btn,
    qt_action_btn,
)

# ── Tablolar ─────────────────────────────────────────────────────────────
from frontend.widgets.tables import (
    qt_table,
    qt_table_view,
    table_item,
    ComboDelegate,
    stok_durumu_badge,
)

# ── Bildirimler ───────────────────────────────────────────────────────────
from frontend.widgets.notifications import (
    Toast,
    toast,
)

# ── Seçiciler ─────────────────────────────────────────────────────────────
from frontend.widgets.selectors import (
    StandartBoySecici,
)

__all__ = [
    # Stil
    "APP_STYLE",
    "TABLE_STYLE",
    "_TABLE_STYLE",
    "_btn_hover",
    # Butonlar
    "qt_btn",
    "qt_icon_btn",
    "qt_action_btn",
    # Tablolar
    "qt_table",
    "qt_table_view",
    "table_item",
    "ComboDelegate",
    "stok_durumu_badge",
    # Bildirimler
    "Toast",
    "toast",
    # Seçiciler
    "StandartBoySecici",
]
