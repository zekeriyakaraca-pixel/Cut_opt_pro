"""
frontend/ui_delik_plani.py — Delik Planı sayfası (3D Animasyonlu)
=================================================================
NC1 dosyalarından yüklenen delik verilerini 3D izometrik olarak ve
animasyonlu 2D yüzey geçişleriyle çizer.
"""

import math
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QComboBox, QSplitter, QTableWidget, QTableWidgetItem,
    QHeaderView, QFileDialog, QMessageBox, QSizePolicy,
    QAbstractItemView, QFrame, QPushButton, QButtonGroup,
    QSpinBox, QDoubleSpinBox, QScrollArea,
    QTabWidget, QCheckBox, QLineEdit
)
from PySide6.QtCore import Qt, QRectF, QPointF, QVariantAnimation, QEasingCurve
from PySide6.QtGui import (
    QFont, QPainter, QPen, QBrush, QColor, QPolygonF,
    QLinearGradient, QRadialGradient
)

from backend.config import RENKLER
from backend.i18n import tr
from frontend.widgets import qt_btn, toast
from controllers.delik_controller import DelikController

# ─── Yüzey rengi eşlemesi (3D widget renklendirmesi için kullanılır) ───
_YUZEY_RENKLER = {
    "v": RENKLER.get("accent",  "#1e90d4"),
    "o": RENKLER.get("success", "#34d399"),
    "u": RENKLER.get("orange",  "#f97316"),
    "h": RENKLER.get("text2",   "#6b82a0"),
}

# ─── Delgi sistemi varsayılan yapılandırması ────────────────────────────
_DEFAULT_DRILLING_SYSTEMS = {
    "1": {"name": "Sistem 1", "surfaces": ["v"],       "tool_lib": {}},
    "2": {"name": "Sistem 2", "surfaces": ["o", "u"],  "tool_lib": {}},
    "3": {"name": "Sistem 3", "surfaces": ["h"],       "tool_lib": {}},
}


def _build_yuzey_to_sistem(drilling_systems: dict) -> dict:
    """Döndürür: {yuzey_kodu: (sistem_etiketi, renk)}"""
    result = {}
    for sys_id in sorted(drilling_systems.keys()):
        sys_cfg = drilling_systems[sys_id]
        label = sys_cfg.get("name", f"Sistem {sys_id}")
        for yuzey in sys_cfg.get("surfaces", []):
            result[yuzey] = (label, _YUZEY_RENKLER.get(yuzey, "#ffffff"))
    return result


class Face3D:
    def __init__(self, pts_3d, color, is_hole=False, z_offset=0.0, is_selected=False):
        self.pts_3d = pts_3d
        self.color = color
        self.is_hole = is_hole
        self.z_offset = z_offset
        self.is_selected = is_selected


# ─────────────────────────────────────────────────────────────────────────────
#  3D Animasyonlu Profil Görsel Widget
# ─────────────────────────────────────────────────────────────────────────────
class Delik3DGorselWidget(QWidget):
    """
    Profil ve üzerindeki delikleri 3D veya Ortho (2D) olarak çizen widget.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self._cinsi: str = ""
        self._profil_detay: dict = {}
        self._delikler: list[dict] = []
        self._uzunluk: float = 1000.0
        self._kesimler: list[dict] = []
        self._secili_delik_idx: int = -1
        
        self.setMinimumSize(400, 300)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet(f"background: {RENKLER.get('surface', '#131c2e')}; border-radius: 8px;")
        
        # 3D Dönüşüm Açıları (Radyan)
        self._yaw = -math.pi / 4
        self._pitch = -math.pi / 6
        self._start_yaw = self._yaw
        self._start_pitch = self._pitch
        self._end_yaw = self._yaw
        self._end_pitch = self._pitch
        self._view_mode = "iso"  # iso, top, front, bottom
        
        # Zoom ve Pan değişkenleri
        self._zoom = 1.0
        self._pan = QPointF(0, 0)
        self._last_mouse_pos = None
        
        # Animasyon motoru
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(600)
        self._anim.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self._anim.valueChanged.connect(self._on_anim_step)

    def wheelEvent(self, event):
        angle = event.angleDelta().y()
        if angle > 0:
            self._zoom *= 1.15
        elif angle < 0:
            self._zoom /= 1.15
        self._zoom = max(0.1, min(self._zoom, 50.0))
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._last_mouse_pos = event.position()

    def mouseMoveEvent(self, event):
        if self._last_mouse_pos is not None:
            delta = event.position() - self._last_mouse_pos
            self._pan += delta
            self._last_mouse_pos = event.position()
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._last_mouse_pos = None

    def set_veri(self, cinsi: str, profil_detay: dict, delikler: list[dict], uzunluk: float,
                 kesimler: list[dict] | None = None):
        self._cinsi = cinsi or ""
        self._profil_detay = profil_detay or {}
        self._delikler = delikler or []
        self._uzunluk = max(uzunluk, 1.0)
        self._kesimler = kesimler or []
        self.update()

    def set_secili_delik(self, idx: int):
        self._secili_delik_idx = idx
        self.update()

    def set_view_mode(self, mode: str):
        self._view_mode = mode
        self._anim.stop()
        
        self._start_yaw = self._yaw
        self._start_pitch = self._pitch
        
        if mode == "iso":
            self._end_yaw = -math.pi / 4
            self._end_pitch = -math.pi / 6
        elif mode == "top":
            self._end_yaw = 0.0
            self._end_pitch = -math.pi / 2
        elif mode == "front":
            self._end_yaw = 0.0
            self._end_pitch = 0.0
        elif mode == "bottom":
            self._end_yaw = 0.0
            self._end_pitch = math.pi / 2
            
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.start()

    def _on_anim_step(self, progress):
        p = float(progress)
        self._yaw = self._start_yaw + (self._end_yaw - self._start_yaw) * p
        self._pitch = self._start_pitch + (self._end_pitch - self._start_pitch) * p
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        W, H = self.width(), self.height()
        bg = QColor(RENKLER.get("surface", "#131c2e"))
        p.fillRect(0, 0, W, H, bg)
        
        # Modern ince grid (ızgara) efekti
        p.setPen(QPen(QColor(255, 255, 255, 8), 1))
        step = 40
        for x in range(0, W, step):
            p.drawLine(x, 0, x, H)
        for y in range(0, H, step):
            p.drawLine(0, y, W, y)

        if not self._profil_detay:
            p.setPen(QColor(RENKLER.get("text2", "#6b82a0")))
            p.setFont(QFont("Segoe UI", 11))
            p.drawText(0, 0, W, H, Qt.AlignmentFlag.AlignCenter, tr("delik_profil_sec"))
            p.end()
            return

        # Geometri verileri
        H_prof = float(self._profil_detay.get("yukseklik", 120))
        B_flans = float(self._profil_detay.get("flans_genislik", 60))
        t_f = float(self._profil_detay.get("flans_kalinlik", 6))
        t_w = float(self._profil_detay.get("web_kalinlik", 4))
        L = self._uzunluk

        # Profil Şekil Tipi (I, U, L, PL)
        shape_type = "I"
        c_up = self._cinsi.upper()
        if any(x in c_up for x in ["U", "UNP", "UPN", "UPE"]):
            shape_type = "U"
        elif any(x in c_up for x in ["L", "KÖŞE"]):
            shape_type = "L"
        elif any(x in c_up for x in ["PL", "LAMA", "FLAT"]):
            shape_type = "PL"

        yaw, pitch = self._yaw, self._pitch

        def rotate_3d(px, py, pz):
            sx = px - L / 2
            sy = py
            sz = pz
            
            x1 = sx * math.cos(yaw) - sz * math.sin(yaw)
            z1 = sx * math.sin(yaw) + sz * math.cos(yaw)
            
            y2 = sy * math.cos(pitch) - z1 * math.sin(pitch)
            z2 = sy * math.sin(pitch) + z1 * math.cos(pitch)
            
            return x1, y2, z2

        # --- Yüzeyleri Oluştur ---
        faces = []
        base_color = QColor(RENKLER.get("orange", "#f97316")) # Ana materyal rengi (Neon Turuncu)
        
        def make_box(x0, x1, y0, y1, z0, z1, col):
            c_top = col.lighter(130)
            c_bot = col.darker(150)
            c_frnt = col
            c_back = col.darker(170)
            
            faces.append(Face3D([(x0,y0,z0), (x1,y0,z0), (x1,y0,z1), (x0,y0,z1)], c_top))
            faces.append(Face3D([(x0,y1,z0), (x1,y1,z0), (x1,y1,z1), (x0,y1,z1)], c_bot))
            faces.append(Face3D([(x0,y0,z1), (x1,y0,z1), (x1,y1,z1), (x0,y1,z1)], c_frnt))
            faces.append(Face3D([(x0,y0,z0), (x1,y0,z0), (x1,y1,z0), (x0,y1,z0)], c_back))
            faces.append(Face3D([(x0,y0,z0), (x0,y0,z1), (x0,y1,z1), (x0,y1,z0)], c_back))
            faces.append(Face3D([(x1,y0,z0), (x1,y0,z1), (x1,y1,z1), (x1,y1,z0)], c_back))

        if shape_type == "I":
            make_box(0, L, -H_prof/2, -H_prof/2+t_f, -B_flans/2, B_flans/2, base_color)
            make_box(0, L, -H_prof/2+t_f, H_prof/2-t_f, -t_w/2, t_w/2, base_color.darker(120))
            make_box(0, L, H_prof/2-t_f, H_prof/2, -B_flans/2, B_flans/2, base_color)
        elif shape_type == "U":
            make_box(0, L, -H_prof/2, -H_prof/2+t_f, -B_flans/2, B_flans/2, base_color)
            make_box(0, L, -H_prof/2+t_f, H_prof/2-t_f, -B_flans/2, -B_flans/2+t_w, base_color.darker(120))
            make_box(0, L, H_prof/2-t_f, H_prof/2, -B_flans/2, B_flans/2, base_color)
        elif shape_type == "L":
            make_box(0, L, -H_prof/2, H_prof/2-t_f, -B_flans/2, -B_flans/2+t_w, base_color.darker(120))
            make_box(0, L, H_prof/2-t_f, H_prof/2, -B_flans/2, B_flans/2, base_color)
        else:
            make_box(0, L, -H_prof/2, H_prof/2, -t_w/2, t_w/2, base_color)

        hole_color = QColor("#050608") # Çok koyu gri
        for i, d in enumerate(self._delikler):
            hx = d.get("x_abs", d.get("x", 0))
            hy_nc1 = d.get("y", 0)
            r = d.get("cap", 14) / 2
            yuzey = d.get("yuzey", "v")
            is_selected = getattr(self, "_secili_delik_idx", -1) == i
            
            planes = []
            if yuzey == "v":
                if shape_type in ["U", "L"]:
                    planes.append(("xy", hx, hy_nc1 - H_prof/2, -B_flans/2 + t_w + 0.1))
                    planes.append(("xy", hx, hy_nc1 - H_prof/2, -B_flans/2 - 0.1))
                else:
                    planes.append(("xy", hx, hy_nc1 - H_prof/2, t_w/2 + 0.1))
                    planes.append(("xy", hx, hy_nc1 - H_prof/2, -t_w/2 - 0.1))
            elif yuzey == "o":
                planes.append(("xz", hx, -H_prof/2 - 0.1, hy_nc1 - B_flans/2))
            elif yuzey == "u":
                planes.append(("xz", hx, H_prof/2 + 0.1, hy_nc1 - B_flans/2))
            elif yuzey == "h":
                if shape_type in ["U", "L"]:
                    planes.append(("xy", hx, hy_nc1 - H_prof/2, -B_flans/2 - 0.1))
                else:
                    planes.append(("xy", hx, hy_nc1 - H_prof/2, -t_w/2 - 0.1))

            for plane, px, py, pz in planes:
                pts = []
                for j in range(16):
                    a = j * math.pi * 2 / 16
                    if plane == "xz":
                        pts.append((px + r*math.cos(a), py, pz + r*math.sin(a)))
                    else:
                        pts.append((px + r*math.cos(a), py + r*math.sin(a), pz))
                faces.append(Face3D(pts, hole_color, is_hole=True, z_offset=0.2, is_selected=is_selected))

        # Projeksiyon ve Bounding Box
        projected_faces = []
        min_x, max_x, min_y, max_y = float('inf'), float('-inf'), float('inf'), float('-inf')
        
        for f in faces:
            proj_pts = []
            for px, py, pz in f.pts_3d:
                rx, ry, rz = rotate_3d(px, py, pz)
                proj_pts.append((rx, ry, rz))
                if rx < min_x: min_x = rx
                if rx > max_x: max_x = rx
                if ry < min_y: min_y = ry
                if ry > max_y: max_y = ry
            projected_faces.append((f, proj_pts))

        # Ekrana Orantılı Sığdırma (Uniform Scale)
        margin = 80
        bw = max(max_x - min_x, 1)
        bh = max(max_y - min_y, 1)
        # Pan ve Zoom uygulanmış scale
        scale = min((W - margin*2) / bw, (H - margin*2) / bh) * self._zoom
        
        cx, cy = W / 2, H / 2
        ox = cx - (min_x + max_x) * scale / 2 + self._pan.x()
        oy = cy - (min_y + max_y) * scale / 2 + self._pan.y()
        
        drawn_faces = []
        for f, proj_pts in projected_faces:
            scaled_pts = [QPointF(ox + pt[0]*scale, oy + pt[1]*scale) for pt in proj_pts]
            avg_z = sum(pt[2] for pt in proj_pts) / len(proj_pts) + f.z_offset
            drawn_faces.append((avg_z, scaled_pts, f.color, f.is_hole, f.is_selected))

        drawn_faces.sort(key=lambda item: item[0]) # En arkadaki ilk çizilir

        # --- Ambient Glow Effect ---
        if self._view_mode == "iso":
            glow_poly = QPolygonF()
            for avg_z, poly_pts, color, is_hole, is_sel in drawn_faces:
                if not is_hole:
                    glow_poly = glow_poly.united(QPolygonF(poly_pts))
            
            p.setPen(Qt.PenStyle.NoPen)
            # Turuncu ışıma (glow)
            glow_color = QColor(249, 115, 22, 12)
            for i in range(1, 4):
                p.setBrush(QBrush(glow_color))
                p.translate(i*3, i*3)
                p.drawPolygon(glow_poly)
                p.translate(-i*6, -i*6)
                p.drawPolygon(glow_poly)
                p.translate(i*3, i*3)

        # --- Yüzeylerin Çizimi (Gradients & Bevels) ---
        for avg_z, poly_pts, color, is_hole, is_selected in drawn_faces:
            qpoly = QPolygonF(poly_pts)
            rect = qpoly.boundingRect()
            
            if is_hole:
                # Delik için Radial Gradient
                grad = QRadialGradient(rect.center(), rect.width() / 2)
                if is_selected:
                    grad.setColorAt(0, QColor("#34d399")) # Parlak yeşil merkez
                    grad.setColorAt(1, QColor("#064e3b")) # Koyu yeşil kenarlar
                else:
                    grad.setColorAt(0, QColor("#000000")) # En dip siyah
                    grad.setColorAt(1, color.lighter(130)) # Kenarlar biraz aydınlık
                p.setBrush(QBrush(grad))
                p.setPen(Qt.PenStyle.NoPen)
            else:
                # Yüzey için Linear Gradient
                grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
                grad.setColorAt(0, color.lighter(115))
                grad.setColorAt(1, color.darker(115))
                p.setBrush(QBrush(grad))
                
                # Kenar (Bevel) efekti: İç ışık
                p.setPen(QPen(QColor(255, 255, 255, 60), 1))
            
            p.drawPolygon(qpoly)
            
            if not is_hole:
                p.setPen(QPen(QColor(0, 0, 0, 90), 1))
                p.drawPolyline(qpoly)

        # --- 2D Modda Ölçü + Kesim Bölgesi (Modern Badge Style) ---
        if self._view_mode != "iso" and self._yaw == 0.0:
            if abs(self._pitch) < 0.1 or abs(abs(self._pitch) - math.pi/2) < 0.1:

                def to_px(x_mm):
                    rx, _, _ = rotate_3d(x_mm, 0, 0)
                    return ox + rx * scale

                rx_start, ry_start, _ = rotate_3d(0, 0, 0)
                px_start = ox + rx_start * scale
                py_bottom = oy + max_y * scale
                py_top    = oy + min_y * scale
                dim_y     = py_bottom + 35
                dim_x     = px_start - 45

                CLR_X    = QColor(RENKLER.get("accent2", "#60a5fa"))
                CLR_Y    = QColor(RENKLER.get("orange", "#f97316"))
                CLR_KESIM = QColor(RENKLER.get("danger", "#ef4444"))
                CLR_FIRE  = QColor(239, 68, 68, 40)
                CLR_POZ   = QColor(RENKLER.get("success", "#10b981"))
                
                font_sm = QFont("Segoe UI", max(7, int(8 / self._zoom)) if self._zoom < 1 else 8, QFont.Weight.Bold)

                # Yardımcı fonksiyon: Modern Hap (Pill) çizimi
                def draw_pill_badge(center_x, center_y, text, bg_color, text_color):
                    p.setFont(font_sm)
                    fm = p.fontMetrics()
                    tw = fm.horizontalAdvance(text)
                    th = fm.height()
                    
                    pad_x = 8
                    pad_y = 4
                    rect = QRectF(center_x - tw/2 - pad_x, center_y - th/2 - pad_y, tw + pad_x*2, th + pad_y*2)
                    
                    p.setPen(QPen(bg_color.darker(150), 1))
                    p.setBrush(QBrush(bg_color))
                    p.drawRoundedRect(rect, (th + pad_y*2)/2, (th + pad_y*2)/2)
                    
                    p.setPen(text_color)
                    p.drawText(rect, Qt.AlignmentFlag.AlignCenter, text)

                # ── Kesim bölgeleri
                if self._kesimler:
                    for i, k in enumerate(self._kesimler):
                        bas = k.get("offset", 0)
                        bit = k.get("bitis", bas + k.get("uzunluk", 0))
                        fp  = k.get("fire_payi", 0)
                        poz_lbl = str(k.get("poz", ""))

                        px_bas = to_px(bas)
                        px_bit = to_px(bit)
                        px_fp  = to_px(bit + fp) if fp > 0 else px_bit

                        p.setPen(QPen(CLR_KESIM, 1.5, Qt.PenStyle.SolidLine))
                        p.drawLine(int(px_bas), int(py_top) - 6, int(px_bas), int(py_bottom) + 6)
                        p.drawLine(int(px_bit), int(py_top) - 6, int(px_bit), int(py_bottom) + 6)

                        if fp > 0 and i < len(self._kesimler) - 1:
                            p.setPen(Qt.PenStyle.NoPen)
                            p.setBrush(QBrush(CLR_FIRE))
                            p.drawRect(int(px_bit), int(py_top), int(px_fp - px_bit), int(py_bottom - py_top))

                            mid_y = int((py_top + py_bottom) / 2)
                            p.setPen(QPen(CLR_KESIM, 1.5, Qt.PenStyle.SolidLine))
                            p.drawLine(int(px_bit), mid_y, int(px_fp), mid_y)
                            
                            draw_pill_badge((px_bit + px_fp)/2, mid_y - 16, f"{fp}mm", QColor("#1e293b"), CLR_KESIM)

                        draw_pill_badge(px_bas + 30, py_top - 16, poz_lbl, QColor("#1e293b"), CLR_POZ)

                # ── Delik ölçü çizgileri
                target_yuzey = "v" if self._view_mode == "front" else ("o" if self._view_mode == "top" else "u")
                yuzey_delikleri = [d for d in self._delikler if d.get("yuzey") == target_yuzey]
                yuzey_delikleri.sort(key=lambda d: d.get("x_abs", 0))

                drawn_xs = set()
                drawn_ys = set()

                # X Eksen çizgisini tek seferde çizmek için en uzak X noktasını bul
                max_px_hole = px_start
                max_py_hole = py_top

                for d in yuzey_delikleri:
                    hx = d.get("x_abs", d.get("x", 0))
                    hy = d.get("y", 0)
                    if self._view_mode == "front":
                        pz_h = 0;  py_h = hy - H_prof / 2
                    else:
                        pz_h = hy - B_flans / 2
                        py_h = -H_prof / 2 if self._view_mode == "top" else H_prof / 2
                    rx_hole, ry_hole, _ = rotate_3d(hx, py_h, pz_h)
                    px_hole = ox + rx_hole * scale
                    py_hole = oy + ry_hole * scale
                    
                    if px_hole > max_px_hole: max_px_hole = px_hole
                    if py_hole > max_py_hole: max_py_hole = py_hole

                # Tek parça X ve Y eksen çizgileri
                if max_px_hole > px_start:
                    p.setPen(QPen(CLR_X, 1.5, Qt.PenStyle.DotLine))
                    p.drawLine(int(px_start), int(dim_y), int(max_px_hole), int(dim_y))
                if max_py_hole > py_top:
                    p.setPen(QPen(CLR_Y, 1.5, Qt.PenStyle.DotLine))
                    p.drawLine(int(dim_x), int(py_top), int(dim_x), int(max_py_hole))

                for d in yuzey_delikleri:
                    hx = d.get("x_abs", d.get("x", 0))
                    hy = d.get("y", 0)

                    if self._view_mode == "front":
                        pz_h = 0;  py_h = hy - H_prof / 2
                    else:
                        pz_h = hy - B_flans / 2
                        py_h = -H_prof / 2 if self._view_mode == "top" else H_prof / 2

                    rx_hole, ry_hole, _ = rotate_3d(hx, py_h, pz_h)
                    px_hole = ox + rx_hole * scale
                    py_hole = oy + ry_hole * scale

                    # X ölçüsü
                    p.setPen(QPen(QColor(255, 255, 255, 40), 1, Qt.PenStyle.DashLine))
                    p.drawLine(int(px_hole), int(py_hole), int(px_hole), int(dim_y))
                    
                    hx_rounded = round(hx, 1)
                    if hx_rounded not in drawn_xs:
                        drawn_xs.add(hx_rounded)
                        draw_pill_badge(px_hole, dim_y, f"{hx:.1f}", QColor("#1e293b"), CLR_X)

                    # Y ölçüsü
                    p.setPen(QPen(QColor(255, 255, 255, 40), 1, Qt.PenStyle.DashLine))
                    p.drawLine(int(dim_x), int(py_hole), int(px_hole), int(py_hole))
                    
                    hy_rounded = round(hy, 1)
                    if hy_rounded not in drawn_ys:
                        drawn_ys.add(hy_rounded)
                        draw_pill_badge(dim_x, py_hole, f"Y:{hy:.1f}", QColor("#1e293b"), CLR_Y)

        p.end()


# ─────────────────────────────────────────────────────────────────────────────
#  Inline CNC Ayarları Paneli (Dialog olmadan doğrudan sayfada)
# ─────────────────────────────────────────────────────────────────────────────
class _CNCSettingsPanel(QWidget):
    """
    Akyapak CNC export ayarlarını doğrudan sayfada gösterir.
    CNCSettingsDialog'un inline versiyonu.
    """
    _CARD_STYLE = f"""
        QFrame#CNCCard {{
            background: {RENKLER.get('surface', '#131c2e')};
            border: 1px solid {RENKLER.get('border', '#1e3a5f')};
            border-radius: 10px;
        }}
    """
    _GRP_TITLE_STYLE = (
        f"color: {RENKLER.get('accent2','#60a5fa')}; font-size: 9pt; font-weight: 700;"
        f" background: transparent; letter-spacing: 0.3px;"
    )
    _LBL_STYLE  = f"color: {RENKLER.get('text2','#6b82a0')}; font-size: 8pt; background: transparent;"
    _SPIN_STYLE = (
        f"QSpinBox, QDoubleSpinBox {{"
        f"  background: {RENKLER.get('bg','#0d1421')}; color: {RENKLER.get('text','#e8edf5')};"
        f"  border: 1px solid {RENKLER.get('border','#1e3a5f')}; border-radius: 4px;"
        f"  padding: 3px 6px; font-size: 8pt; min-width: 72px; }}"
        f"QSpinBox::up-button, QDoubleSpinBox::up-button,"
        f"QSpinBox::down-button, QDoubleSpinBox::down-button {{ width: 14px; }}"
    )
    _TBL_STYLE = (
        f"QTableWidget {{ background: {RENKLER.get('bg','#0d1421')};"
        f"  color: {RENKLER.get('text','#e8edf5')};"
        f"  border: 1px solid {RENKLER.get('border','#1e3a5f')}; border-radius: 6px; gridline-color: {RENKLER.get('border','#1e3a5f')}; }}"
        f"QHeaderView::section {{ background: {RENKLER.get('surface2','#1a2540')};"
        f"  color: {RENKLER.get('text2','#6b82a0')}; border: none; padding: 4px; font-size: 8pt; font-weight: 600; }}"
        f"QTableWidget::item {{ padding: 3px; font-size: 8pt; }}"
        f"QTableWidget::item:selected {{ background: {RENKLER.get('accent','#3b82f6')}22; color: {RENKLER.get('accent2','#60a5fa')}; }}"
    )

    def __init__(self, parent=None):
        super().__init__(parent)
        self._sistem_tabs: dict[str, dict] = {}
        self._build()
        self._load_from_config()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        card = QFrame()
        card.setObjectName("CNCCard")
        card.setStyleSheet(self._CARD_STYLE)
        card_lay = QVBoxLayout(card)
        card_lay.setContentsMargins(14, 12, 14, 12)
        card_lay.setSpacing(8)

        # ── Başlık ──────────────────────────────────────────────
        hdr = QHBoxLayout()
        icon_lbl = QLabel("⚙")
        icon_lbl.setStyleSheet(f"color: {RENKLER.get('success','#10b981')}; font-size: 12pt; background: transparent;")
        title = QLabel("Akyapak CNC Expert Ayarları")
        title.setStyleSheet(self._GRP_TITLE_STYLE)
        self._btn_save = QPushButton("💾 Kaydet")
        self._btn_save.setFixedHeight(26)
        self._btn_save.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_save.setStyleSheet(
            f"QPushButton {{ background: {RENKLER.get('surface2','#1a2540')}; color: {RENKLER.get('text2','#6b82a0')};"
            f"  border: 1px solid {RENKLER.get('border','#1e3a5f')}; border-radius: 4px; padding: 2px 10px; font-size: 8pt; }}"
            f"QPushButton:hover {{ border-color: {RENKLER.get('accent','#3b82f6')}; color: {RENKLER.get('text','#e8edf5')}; }}"
        )
        self._btn_save.clicked.connect(self.save_defaults)
        hdr.addWidget(icon_lbl)
        hdr.addWidget(title)
        hdr.addStretch()
        hdr.addWidget(self._btn_save)
        card_lay.addLayout(hdr)

        # Ayırıcı çizgi
        sep = QFrame(); sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet(f"color: {RENKLER.get('border','#1e3a5f')};"); card_lay.addWidget(sep)

        # ── Genel Parametreler (2 sütun grid) ──────────────────
        params_grid = QHBoxLayout()
        params_grid.setSpacing(10)

        col1 = QVBoxLayout(); col1.setSpacing(4)
        col2 = QVBoxLayout(); col2.setSpacing(4)

        def _row(label, widget):
            h = QHBoxLayout(); h.setSpacing(6)
            lbl = QLabel(label); lbl.setStyleSheet(self._LBL_STYLE)
            h.addWidget(lbl, 1); h.addWidget(widget)
            return h

        self.sp_prefix = QSpinBox(); self.sp_prefix.setRange(1, 999); self.sp_prefix.setStyleSheet(self._SPIN_STYLE)
        self.sp_id     = QSpinBox(); self.sp_id.setRange(1, 99999);   self.sp_id.setStyleSheet(self._SPIN_STYLE)
        self.sp_safe_z = QDoubleSpinBox(); self.sp_safe_z.setRange(0, 1000); self.sp_safe_z.setDecimals(1); self.sp_safe_z.setStyleSheet(self._SPIN_STYLE)
        self.sp_ret_z  = QDoubleSpinBox(); self.sp_ret_z.setRange(0, 1000);  self.sp_ret_z.setDecimals(1);  self.sp_ret_z.setStyleSheet(self._SPIN_STYLE)
        self.sp_break  = QDoubleSpinBox(); self.sp_break.setRange(0, 50);    self.sp_break.setDecimals(1);  self.sp_break.setStyleSheet(self._SPIN_STYLE)
        self.sp_initial_waste = QDoubleSpinBox(); self.sp_initial_waste.setRange(0, 200);   self.sp_initial_waste.setDecimals(1); self.sp_initial_waste.setStyleSheet(self._SPIN_STYLE)
        self.sp_c_pos_offset  = QDoubleSpinBox(); self.sp_c_pos_offset.setRange(0, 99999); self.sp_c_pos_offset.setDecimals(1);  self.sp_c_pos_offset.setStyleSheet(self._SPIN_STYLE)

        col1.addLayout(_row("Dosya Öneki:", self.sp_prefix))
        col1.addLayout(_row("CNC İş ID:", self.sp_id))
        col1.addLayout(_row("Güvenli Z:", self.sp_safe_z))
        col1.addLayout(_row("İlk Fire (mm):", self.sp_initial_waste))
        col2.addLayout(_row("Z Dönüş:", self.sp_ret_z))
        col2.addLayout(_row("Patlatma Payı:", self.sp_break))
        col2.addLayout(_row("C-Pos Ofset:", self.sp_c_pos_offset))
        col2.addStretch()

        params_grid.addLayout(col1, 1)
        params_grid.addLayout(col2, 1)
        card_lay.addLayout(params_grid)

        # ── Ayırıcı çizgi ───────────────────────────────────────
        sep2 = QFrame(); sep2.setFrameShape(QFrame.Shape.HLine)
        sep2.setStyleSheet(f"color: {RENKLER.get('border','#1e3a5f')};"); card_lay.addWidget(sep2)

        # ── Delgi Sistemleri ────────────────────────────────────
        sys_lbl = QLabel("Delgi Sistemleri")
        sys_lbl.setStyleSheet(self._GRP_TITLE_STYLE)
        card_lay.addWidget(sys_lbl)

        self._tab_widget = QTabWidget()
        self._tab_widget.setFixedHeight(230)
        self._tab_widget.setStyleSheet(
            f"QTabWidget::pane {{ border: 1px solid {RENKLER.get('border','#1e3a5f')}; border-radius: 6px; }}"
            f"QTabBar::tab {{ background: {RENKLER.get('surface2','#1a2540')}; color: {RENKLER.get('text2','#6b82a0')};"
            f"  border: 1px solid {RENKLER.get('border','#1e3a5f')}; border-bottom: none;"
            f"  padding: 4px 10px; font-size: 8pt; border-top-left-radius: 4px; border-top-right-radius: 4px; }}"
            f"QTabBar::tab:selected {{ background: {RENKLER.get('surface','#131c2e')}; color: {RENKLER.get('accent2','#60a5fa')}; }}"
        )
        card_lay.addWidget(self._tab_widget)

        _btn_s2 = (
            f"QPushButton {{ background: {RENKLER.get('surface2','#1a2540')}; color: {RENKLER.get('text2','#6b82a0')};"
            f"  border: 1px solid {RENKLER.get('border','#1e3a5f')}; border-radius: 4px; padding: 2px 10px; font-size: 8pt; }}"
            f"QPushButton:hover {{ color: {RENKLER.get('text','#e8edf5')}; border-color: {RENKLER.get('accent','#3b82f6')}; }}"
        )
        sys_btns = QHBoxLayout(); sys_btns.setSpacing(6)
        btn_add_sys = QPushButton("+ Sistem Ekle"); btn_add_sys.setStyleSheet(_btn_s2); btn_add_sys.setFixedHeight(24)
        btn_del_sys = QPushButton("− Sistem Sil");  btn_del_sys.setStyleSheet(_btn_s2); btn_del_sys.setFixedHeight(24)
        btn_add_sys.clicked.connect(self._add_new_sistem)
        btn_del_sys.clicked.connect(self._remove_current_sistem)
        sys_btns.addWidget(btn_add_sys); sys_btns.addWidget(btn_del_sys); sys_btns.addStretch()
        card_lay.addLayout(sys_btns)

        root.addWidget(card)

    def _make_sistem_tab_widget(self, sys_id: str, sys_cfg: dict):
        """Bir delgi sistemi için sekme widget'ı oluşturur. (widget, refs_dict) döndürür."""
        _btn_s = (
            f"QPushButton {{ background: {RENKLER.get('surface2','#1a2540')}; color: {RENKLER.get('text2','#6b82a0')};"
            f"  border: 1px solid {RENKLER.get('border','#1e3a5f')}; border-radius: 4px; padding: 2px 8px; font-size: 8pt; }}"
            f"QPushButton:hover {{ color: {RENKLER.get('text','#e8edf5')}; border-color: {RENKLER.get('accent','#3b82f6')}; }}"
        )
        _cb_s = (
            f"QCheckBox {{ color: {RENKLER.get('text2','#6b82a0')}; font-size: 8pt; background: transparent; spacing: 4px; }}"
            f"QCheckBox::indicator {{ width: 13px; height: 13px; border: 1px solid {RENKLER.get('border','#1e3a5f')}; border-radius: 3px; background: {RENKLER.get('bg','#0d1421')}; }}"
            f"QCheckBox::indicator:checked {{ background: {RENKLER.get('accent','#3b82f6')}; }}"
        )
        _le_s = (
            f"QLineEdit {{ background: {RENKLER.get('bg','#0d1421')}; color: {RENKLER.get('text','#e8edf5')};"
            f"  border: 1px solid {RENKLER.get('border','#1e3a5f')}; border-radius: 4px; padding: 2px 6px; font-size: 8pt; }}"
        )

        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(8, 6, 8, 6)
        lay.setSpacing(5)

        # Sistem adı
        name_row = QHBoxLayout(); name_row.setSpacing(6)
        name_lbl = QLabel("Sistem Adı:"); name_lbl.setStyleSheet(self._LBL_STYLE)
        name_edit = QLineEdit(sys_cfg.get("name", f"Sistem {sys_id}"))
        name_edit.setStyleSheet(_le_s)
        name_row.addWidget(name_lbl); name_row.addWidget(name_edit, 1)
        lay.addLayout(name_row)

        # Yüzey atamaları
        surf_row = QHBoxLayout(); surf_row.setSpacing(8)
        surfs = sys_cfg.get("surfaces", [])
        cb_v = QCheckBox("Gövde (v)");       cb_v.setChecked("v" in surfs); cb_v.setStyleSheet(_cb_s)
        cb_o = QCheckBox("Üst Flanş (o)");   cb_o.setChecked("o" in surfs); cb_o.setStyleSheet(_cb_s)
        cb_u = QCheckBox("Alt Flanş (u)");   cb_u.setChecked("u" in surfs); cb_u.setStyleSheet(_cb_s)
        cb_h = QCheckBox("Arka (h)");         cb_h.setChecked("h" in surfs); cb_h.setStyleSheet(_cb_s)
        for cb in [cb_v, cb_o, cb_u, cb_h]:
            surf_row.addWidget(cb)
        surf_row.addStretch()
        lay.addLayout(surf_row)

        # Takım kütüphanesi tablosu
        tbl = QTableWidget()
        tbl.setColumnCount(5)
        tbl.setHorizontalHeaderLabels(["Çap (mm)", "Takım (T)", "Devir (S)", "İlerleme (F)", "Z Derinliği (mm)"])
        tbl.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        tbl.setFixedHeight(80)
        tbl.setStyleSheet(self._TBL_STYLE)
        tbl.setShowGrid(True)
        for cap, vals in sys_cfg.get("tool_lib", {}).items():
            r = tbl.rowCount(); tbl.insertRow(r)
            for ci, v in enumerate([cap, vals.get("t", ""), vals.get("s", ""), vals.get("f", ""), vals.get("z", "")]):
                item = QTableWidgetItem(str(v))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                tbl.setItem(r, ci, item)
        lay.addWidget(tbl)

        # Tablo butonları
        tbl_btn_row = QHBoxLayout(); tbl_btn_row.setSpacing(4)
        btn_add = QPushButton("+ Ekle"); btn_add.setStyleSheet(_btn_s); btn_add.setFixedHeight(22)
        btn_del = QPushButton("− Sil");  btn_del.setStyleSheet(_btn_s); btn_del.setFixedHeight(22)
        btn_add.clicked.connect(lambda: self._add_tool_row_to(tbl))
        btn_del.clicked.connect(lambda: self._del_tool_row_from(tbl))
        tbl_btn_row.addWidget(btn_add); tbl_btn_row.addWidget(btn_del); tbl_btn_row.addStretch()
        lay.addLayout(tbl_btn_row)

        # Sekme başlığı canlı güncelleme
        idx_ref = [None]
        def _on_name_change(txt, _idx_ref=idx_ref, _sys_id=sys_id):
            if _idx_ref[0] is not None:
                self._tab_widget.setTabText(_idx_ref[0], txt or f"Sistem {_sys_id}")
        name_edit.textChanged.connect(_on_name_change)

        refs = {
            "name_edit": name_edit,
            "cb_v": cb_v, "cb_o": cb_o, "cb_u": cb_u, "cb_h": cb_h,
            "tool_table": tbl,
            "idx_ref": idx_ref,
        }
        return w, refs

    def _add_sistem_tab(self, sys_id: str, sys_cfg: dict):
        widget, refs = self._make_sistem_tab_widget(sys_id, sys_cfg)
        idx = self._tab_widget.addTab(widget, sys_cfg.get("name", f"Sistem {sys_id}"))
        refs["idx_ref"][0] = idx
        self._sistem_tabs[sys_id] = refs

    def _add_new_sistem(self):
        new_id = str(max((int(k) for k in self._sistem_tabs.keys()), default=0) + 1)
        self._add_sistem_tab(new_id, {"name": f"Sistem {new_id}", "surfaces": [], "tool_lib": {}})
        self._tab_widget.setCurrentIndex(self._tab_widget.count() - 1)

    def _remove_current_sistem(self):
        if self._tab_widget.count() <= 1:
            return
        idx = self._tab_widget.currentIndex()
        sys_id = list(self._sistem_tabs.keys())[idx]
        self._tab_widget.removeTab(idx)
        del self._sistem_tabs[sys_id]
        # Kalan sekmelerin idx_ref'lerini güncelle
        for i, (_, refs) in enumerate(self._sistem_tabs.items()):
            refs["idx_ref"][0] = i

    def _add_tool_row_to(self, tbl: QTableWidget, cap="", t="", s="", f="", z=""):
        r = tbl.rowCount()
        tbl.insertRow(r)
        for ci, val in enumerate([cap, t, s, f, z]):
            item = QTableWidgetItem(str(val))
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            tbl.setItem(r, ci, item)

    def _del_tool_row_from(self, tbl: QTableWidget):
        for r in sorted({i.row() for i in tbl.selectedItems()}, reverse=True):
            tbl.removeRow(r)

    def _load_from_config(self):
        from backend.veri import load_app_config
        config = load_app_config()
        cnc = config.get("cnc_settings", {
            "start_prefix": 188, "start_id": 9911,
            "safe_z": 20.0, "return_z": 350.0,
            "initial_waste": 50.0, "c_pos_offset": 1963.5,
            "breakthrough": 5.0,
        })
        self.sp_prefix.setValue(cnc.get("start_prefix", 188))
        self.sp_id.setValue(cnc.get("start_id", 9911))
        self.sp_safe_z.setValue(cnc.get("safe_z", 20.0))
        self.sp_ret_z.setValue(cnc.get("return_z", 350.0))
        self.sp_break.setValue(cnc.get("breakthrough", 5.0))
        self.sp_initial_waste.setValue(cnc.get("initial_waste", 50.0))
        self.sp_c_pos_offset.setValue(cnc.get("c_pos_offset", 1963.5))
        # Delgi sistemlerini yükle
        self._tab_widget.clear()
        self._sistem_tabs.clear()
        drill_sys = cnc.get("drilling_systems", _DEFAULT_DRILLING_SYSTEMS)
        # Eski config'den geçiş: tool_lib varsa Sistem 1'e ata
        if not drill_sys and cnc.get("tool_lib"):
            drill_sys = {
                "1": {"name": "Sistem 1", "surfaces": ["v"],       "tool_lib": cnc.get("tool_lib", {})},
                "2": {"name": "Sistem 2", "surfaces": ["o", "u"],  "tool_lib": {}},
                "3": {"name": "Sistem 3", "surfaces": ["h"],       "tool_lib": {}},
            }
        for sys_id in sorted(drill_sys.keys()):
            self._add_sistem_tab(sys_id, drill_sys[sys_id])

    def get_settings(self) -> dict:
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
        # Union takım kütüphanesi — geriye dönük uyumluluk için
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

    def save_defaults(self):
        from backend.veri import load_app_config, save_app_config
        config = load_app_config()
        config["cnc_settings"] = self.get_settings()
        save_app_config(config)
        orig = self._btn_save.text()
        self._btn_save.setText("✓ Kaydedildi")
        from PySide6.QtCore import QTimer
        QTimer.singleShot(1500, lambda: self._btn_save.setText(orig))


# ─────────────────────────────────────────────────────────────────────────────
#  Delik Planı Sayfası
# ─────────────────────────────────────────────────────────────────────────────
class DelikPlaniPage(QWidget):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self._sonuclar: dict = {}
        self._ctrl: DelikController | None = None
        self._build()

        from frontend.state.signals import get_signals
        get_signals().optimizasyon_tamamlandi.connect(self.set_sonuclar)
        get_signals().delikler_degisti.connect(self.refresh)

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 14)
        layout.setSpacing(10)

        # ── Ortak stiller ───────────────────────────────────────
        _C = RENKLER
        cb_style = (
            f"QComboBox {{ background: {_C.get('bg','#0d1421')}; border: 1px solid {_C.get('border','#1e3a5f')};"
            f"  border-radius: 6px; padding: 5px 10px; color: {_C.get('text','#e8edf5')}; font-size: 9pt; }}"
            f"QComboBox:hover {{ border-color: {_C.get('accent','#3b82f6')}; }}"
            f"QComboBox::drop-down {{ width: 18px; border-left: none; }}"
            f"QComboBox QAbstractItemView {{ background: {_C.get('surface2','#1a2540')}; border: 1px solid {_C.get('border','#1e3a5f')};"
            f"  selection-background-color: {_C.get('accent','#3b82f6')}; selection-color: white; outline: none; }}"
        )
        card_style = (
            f"QFrame#ToolbarCard {{ background: {_C.get('surface','#131c2e')};"
            f"  border: 1px solid {_C.get('border','#1e3a5f')}; border-radius: 10px; }}"
        )
        lbl_style = f"color: {_C.get('text2','#6b82a0')}; font-size: 9pt; font-weight: 600; background: transparent;"
        seg_btn_style = (
            f"QPushButton {{ background: transparent; color: {_C.get('text2','#6b82a0')}; border: none;"
            f"  padding: 6px 14px; border-radius: 5px; font-weight: 600; font-size: 8pt; }}"
            f"QPushButton:hover {{ background: {_C.get('surface2','#1a2540')}; color: {_C.get('text','#e8edf5')}; }}"
            f"QPushButton:checked {{ background: {_C.get('accent','#3b82f6')}; color: white; }}"
        )

        # ── Başlık + özet ────────────────────────────────────────
        header_row = QHBoxLayout()
        baslik = QLabel(f"⚙  {tr('delik_plani_baslik')}")
        baslik.setFont(QFont("Segoe UI", 15, QFont.Weight.ExtraBold))
        baslik.setStyleSheet(f"color: {_C.get('text','#e8edf5')};")
        self._ozet_lbl = QLabel("")
        self._ozet_lbl.setStyleSheet(
            f"color: {_C.get('accent2','#60a5fa')}; font-size: 9pt; font-weight: 600;"
            f" background: {_C.get('surface2','#1a2540')}; padding: 4px 12px;"
            f" border-radius: 12px; border: 1px solid {_C.get('border','#1e3a5f')};"
        )
        header_row.addWidget(baslik)
        header_row.addStretch()
        header_row.addWidget(self._ozet_lbl)
        layout.addLayout(header_row)

        # ── Toolbar Card ─────────────────────────────────────────
        toolbar_card = QFrame(); toolbar_card.setObjectName("ToolbarCard")
        toolbar_card.setStyleSheet(card_style)
        tb = QHBoxLayout(toolbar_card)
        tb.setContentsMargins(16, 10, 16, 10); tb.setSpacing(10)

        def _lbl(text):
            l = QLabel(text); l.setStyleSheet(lbl_style); return l

        self.mod_cb = QComboBox()
        self.mod_cb.addItems([tr("delik_modu_parca"), tr("delik_modu_cubuk")])
        self.mod_cb.setStyleSheet(cb_style)
        self.mod_cb.currentIndexChanged.connect(self._on_mod_degisti)

        self.profil_cb = QComboBox()
        self.profil_cb.setMinimumWidth(120)
        self.profil_cb.setStyleSheet(cb_style)
        self.profil_cb.currentTextChanged.connect(self._on_profil_degisti)

        self.oge_cb = QComboBox()
        self.oge_cb.setMinimumWidth(200)
        self.oge_cb.setStyleSheet(cb_style)
        self.oge_cb.currentIndexChanged.connect(self._on_oge_degisti)

        tb.addWidget(_lbl(tr("delik_modu") + ":"))
        tb.addWidget(self.mod_cb)
        tb.addWidget(_lbl(tr("form_profil_cinsi") + ":"))
        tb.addWidget(self.profil_cb)
        tb.addWidget(_lbl(tr("delik_parca_sec") + ":"))
        tb.addWidget(self.oge_cb)
        tb.addStretch()

        # Export butonları
        _btn_s = (
            f"QPushButton {{ border-radius: 6px; font-weight: 700; font-size: 9pt; padding: 6px 14px; }}"
        )
        self._btn_pdf = qt_btn(self, "📄 " + tr("btn_pdf_delik"), self._pdf_kaydet, _C.get("accent","#1e90d4"))
        self._btn_txt = qt_btn(self, "📝 " + tr("btn_txt_delik"), self._txt_kaydet, _C.get("surface2","#1c2a3d"))
        self._btn_cnc = qt_btn(self, "▶ Akyapak CNC (.PRG)", self._export_cnc, _C.get("success","#10b981"))
        for b in [self._btn_pdf, self._btn_txt, self._btn_cnc]:
            b.setStyleSheet(b.styleSheet() + _btn_s)
        tb.addWidget(self._btn_pdf)
        tb.addWidget(self._btn_txt)
        tb.addWidget(self._btn_cnc)
        layout.addWidget(toolbar_card)

        # ── Ana içerik: sol (tablo + CNC ayarları) | sağ (3D) ──
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.setStyleSheet(f"QSplitter::handle {{ background: {_C.get('bg','#0d1421')}; width: 10px; }}")

        # ── Sol panel ────────────────────────────────────────────
        left_widget = QWidget()
        left_lay = QVBoxLayout(left_widget)
        left_lay.setContentsMargins(0, 0, 0, 0)
        left_lay.setSpacing(8)

        # Görünüm butonları (segmented control)
        seg_container = QFrame()
        seg_container.setStyleSheet(
            f"QFrame {{ background: {_C.get('surface','#131c2e')}; border: 1px solid {_C.get('border','#1e3a5f')}; border-radius: 7px; }}"
        )
        seg_lay = QHBoxLayout(seg_container)
        seg_lay.setContentsMargins(3, 3, 3, 3); seg_lay.setSpacing(2)

        self.btn_grp = QButtonGroup(self)
        for i, label in enumerate([
            tr("delik_view_iso"), tr("delik_view_top"),
            tr("delik_view_front"), tr("delik_view_bottom")
        ]):
            btn = QPushButton(label)
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setStyleSheet(seg_btn_style)
            self.btn_grp.addButton(btn, i)
            seg_lay.addWidget(btn)
        self.btn_grp.button(0).setChecked(True)
        self.btn_grp.idClicked.connect(self._on_view_mode_clicked)
        left_lay.addWidget(seg_container)

        # Delik tablosu
        self.tablo = QTableWidget()
        self.tablo.setColumnCount(5)
        self.tablo.setHorizontalHeaderLabels([
            tr("delik_tablo_poz"), "X (mm)", "Y (mm)", tr("delik_tablo_cap"), tr("delik_tablo_sistem")
        ])
        self.tablo.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tablo.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tablo.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tablo.setShowGrid(False)
        self.tablo.setStyleSheet(f"""
            QTableWidget {{
                background: {_C.get('surface','#131c2e')};
                color: {_C.get('text','#e8edf5')};
                border: 1px solid {_C.get('border','#1e3a5f')};
                border-radius: 10px; outline: none;
            }}
            QTableWidget::item {{
                border-bottom: 1px solid {_C.get('border','#1e3a5f')}20;
                padding: 4px; font-size: 9pt;
            }}
            QTableWidget::item:selected {{
                background: {_C.get('accent','#3b82f6')}22;
                color: {_C.get('accent2','#60a5fa')};
            }}
            QHeaderView::section {{
                background: {_C.get('surface2','#1c2a3d')};
                color: {_C.get('text2','#6b82a0')};
                border: none;
                border-bottom: 2px solid {_C.get('border','#1e3a5f')};
                padding: 6px; font-weight: 700; font-size: 8pt;
            }}
        """)
        self.tablo.itemSelectionChanged.connect(self._on_table_selection)
        left_lay.addWidget(self.tablo, 1)   # stretch=1 → tablo büyür

        # Inline CNC ayarları paneli
        self._cnc_panel = _CNCSettingsPanel()
        left_lay.addWidget(self._cnc_panel, 0)

        self.splitter.addWidget(left_widget)

        # ── Sağ panel: 3D görsel ─────────────────────────────────
        self.gorsel = Delik3DGorselWidget()
        self.gorsel.setStyleSheet(
            f"background: {_C.get('surface','#131c2e')};"
            f" border: 1px solid {_C.get('border','#1e3a5f')}; border-radius: 12px;"
        )
        self.splitter.addWidget(self.gorsel)

        self.splitter.setStretchFactor(0, 2)
        self.splitter.setStretchFactor(1, 3)
        layout.addWidget(self.splitter, 1)

    def set_sonuclar(self, sonuclar: dict) -> None:
        self._sonuclar = sonuclar or {}
        self.refresh()

    def cleanup(self):
        """Global sinyallerden çıkar — sayfa kapatılırken çağrılır."""
        from frontend.state.signals import get_signals
        try:
            get_signals().optimizasyon_tamamlandi.disconnect(self.set_sonuclar)
            get_signals().delikler_degisti.disconnect(self.refresh)
        except RuntimeError:
            pass

    def refresh(self) -> None:
        if self.app.data:
            self._ctrl = DelikController(self.app.data, self._sonuclar)
            
            # Profil listesini güncelle
            self.profil_cb.blockSignals(True)
            self.profil_cb.clear()
            # Hem stokta parçası olan hem de optimizasyonu olan profilleri al
            profiller = []
            if self.mod_cb.currentIndex() == 0: # Parça Bazlı
                profiller = list(set(p.get("cinsi") for p in self.app.data.get("parcalar", []) if p.get("delikler")))
            else: # Kesim Planı
                profiller = self._ctrl.profil_listesi()
            
            self.profil_cb.addItems(sorted(profiller))
            self.profil_cb.blockSignals(False)
            self._on_profil_degisti(self.profil_cb.currentText())

    def _on_mod_degisti(self, idx):
        self.refresh()

    def _on_profil_degisti(self, profil: str):
        self.oge_cb.blockSignals(True)
        self.oge_cb.clear()
        if not profil:
            self.oge_cb.blockSignals(False)
            self._guncelle_ekran()
            return

        if self.mod_cb.currentIndex() == 0: # Parça Bazlı
            parcalar = [p for p in self.app.data.get("parcalar", []) if p.get("cinsi") == profil and p.get("delikler")]
            for p in parcalar:
                self.oge_cb.addItem(f"{p.get('poz')} (L={p.get('uzunluk')}mm)", userData=p)
        else: # Kesim Planı Bazlı
            cubuklar = self._ctrl.cubuk_delik_listesi(profil)
            for c in cubuklar:
                self.oge_cb.addItem(f"Çubuk #{c.get('cubuk_no')} (Stok={c.get('stok_boyu')}mm)", userData=c)
                
        self.oge_cb.blockSignals(False)
        self._on_oge_degisti(0)

    def _on_oge_degisti(self, idx):
        self._guncelle_ekran()

    def _on_table_selection(self):
        rows = self.tablo.selectedItems()
        if rows:
            self.gorsel.set_secili_delik(rows[0].row())
        else:
            self.gorsel.set_secili_delik(-1)

    def _on_view_mode_clicked(self, btn_id):
        modes = {0: "iso", 1: "top", 2: "front", 3: "bottom"}
        self.gorsel.set_view_mode(modes.get(btn_id, "iso"))

    def _guncelle_ekran(self):
        self.tablo.setRowCount(0)
        profil = self.profil_cb.currentText()
        if not profil or self.oge_cb.currentIndex() == -1:
            self.gorsel.set_veri("", {}, [], 1000)
            return

        oge = self.oge_cb.currentData()
        if not oge:
            return

        # Profil Detayı
        profil_detay = {}
        for p in self.app.data.get("parcalar", []):
            if p.get("cinsi") == profil and p.get("profil_detay"):
                profil_detay = p["profil_detay"]
                break

        delikler_listesi = []
        uzunluk = 1000
        
        kesimler_listesi = []
        if self.mod_cb.currentIndex() == 0:  # Parça bazlı
            uzunluk = oge.get("uzunluk", 1000)
            for d in oge.get("delikler", []):
                dx = d.get("x", 0)
                delikler_listesi.append({"x_abs": dx, "x": dx, "y": d.get("y", 0),
                                         "cap": d.get("cap", 14), "yuzey": d.get("yuzey", "v"),
                                         "poz": oge.get("poz")})
        else:  # Çubuk bazlı
            uzunluk = oge.get("stok_boyu", 6000)
            kesimler_listesi = oge.get("kesimler", [])
            for k in kesimler_listesi:
                for d in k.get("delikler", []):
                    delikler_listesi.append(d)

        # Tabloyu Doldur
        _sistem_map = _build_yuzey_to_sistem(
            self._cnc_panel.get_settings().get("drilling_systems", _DEFAULT_DRILLING_SYSTEMS)
        )
        for d in delikler_listesi:
            row = self.tablo.rowCount()
            self.tablo.insertRow(row)
            self.tablo.setItem(row, 0, _tablo_item(str(d.get("poz", ""))))
            self.tablo.setItem(row, 1, _tablo_item(f"{d.get('x_abs', 0):.2f}"))
            self.tablo.setItem(row, 2, _tablo_item(f"{d.get('y', 0):.2f}"))
            self.tablo.setItem(row, 3, _tablo_item(f"{d.get('cap', 0):.2f}"))
            yuzey = d.get("yuzey", "")
            label, color = _sistem_map.get(yuzey, (yuzey, "#ffffff"))
            item = _tablo_item(label)
            item.setForeground(QColor(color))
            self.tablo.setItem(row, 4, item)

        self.gorsel.set_veri(profil, profil_detay, delikler_listesi, uzunluk,
                             kesimler=kesimler_listesi)
        self._ozet_lbl.setText(f"Toplam Delik: {len(delikler_listesi)}")

    def _export_cnc(self):
        profil = self.profil_cb.currentText()
        oge    = self.oge_cb.currentData()

        # ── Eksik seçim kontrolü ─────────────────────────────────
        if not profil or not oge:
            QMessageBox.warning(
                self, tr("msg_uyari"),
                "Dışa aktarılacak bir öğe seçin.\n\n"
                "• Profil Cinsi seçilmemiş\n• Parça / Çubuk seçilmemiş"
            )
            return

        # ── Takım kütüphanesi dolu mu? ───────────────────────────
        settings = self._cnc_panel.get_settings()
        if not settings.get("tool_lib"):
            QMessageBox.warning(
                self, "Eksik Ayar",
                "CNC Ayarları panelinde en az bir takım tanımlanmalıdır.\n"
                "Delik çapı ve takım numarasını girerek ▶ Export butonuna tekrar basın."
            )
            return

        # ── Profil veritabanı eksiği kontrolü ───────────────────
        from backend.config import load_profil_db, PROFIL_DB_FILE
        import json
        db     = load_profil_db()
        db_dict = {p["kod"].strip().upper(): p for p in db}
        c_up   = str(profil).strip().upper()

        if c_up not in db_dict or "h" not in db_dict[c_up]:
            from frontend.dialogs.missing_profile_dialog import MissingProfileDialog
            missing_dlg = MissingProfileDialog(profil, self)
            if missing_dlg.exec():
                if c_up not in db_dict:
                    yeni_profil = {"kod": profil, "tanim": profil, "kg_m": 0.0, "tip": "Diğer"}
                    yeni_profil.update(missing_dlg.dims)
                    db.append(yeni_profil)
                else:
                    for p in db:
                        if p["kod"].strip().upper() == c_up:
                            p.update(missing_dlg.dims)
                            break
                try:
                    with open(PROFIL_DB_FILE, "w", encoding="utf-8") as f:
                        json.dump({"profiller": db}, f, ensure_ascii=False, indent=2)
                except Exception as e:
                    QMessageBox.warning(self, tr("msg_hata"),
                                        f"Profil veritabanı kaydedilemedi:\n{e}")
                    return
            else:
                QMessageBox.warning(
                    self, "İptal",
                    "Eksik profil boyutları girilmediği için dışa aktarım iptal edildi."
                )
                return

        # ── Çıktı klasörünü seç ve export et ────────────────────
        dir_path = QFileDialog.getExistingDirectory(
            self, "Akyapak PRG Çıktı Klasörünü Seçin"
        )
        if not dir_path:
            return

        from backend.cnc_export_manager import CNCExportManager
        manager  = CNCExportManager(self.app.data, settings)
        mod_str  = "parca" if self.mod_cb.currentIndex() == 0 else "cubuk"
        basarili, mesaj = manager.export_item(dir_path, mod_str, profil, oge)

        if basarili:
            QMessageBox.information(self, tr("msg_basarili"), mesaj)
            # Mevcut ayarları varsayılan olarak kaydet
            self._cnc_panel.save_defaults()
        else:
            QMessageBox.warning(self, tr("msg_hata"), mesaj)

    def _pdf_kaydet(self):
        if not self._ctrl: return
        cinsi = self.profil_cb.currentText()
        if not cinsi: return
        
        # mod_cb değerine göre ilgili fonksiyon çağrılır.
        is_parca_modu = (self.mod_cb.currentIndex() == 0)
        
        dosya, _ = QFileDialog.getSaveFileName(
            self, tr("pdf_delik_karti"),
            f"delik_plani_{cinsi}.pdf", "PDF (*.pdf)")
        if not dosya: return
        try:
            if is_parca_modu:
                self._ctrl.pdf_parca_delik_plani_kaydet(dosya, cinsi)
            else:
                self._ctrl.pdf_delik_karti_kaydet(dosya, cinsi)
            toast(self, tr("msg_delik_pdf_kaydedildi"), "success")
        except Exception as e:
            QMessageBox.critical(self, tr("msg_hata"), tr("msg_delik_kayit_hata", e=str(e)))

    def _txt_kaydet(self):
        if not self._ctrl: return
        cinsi = self.profil_cb.currentText()
        if not cinsi: return
        dosya, _ = QFileDialog.getSaveFileName(
            self, tr("txt_delik_raporu"),
            f"delik_raporu_{cinsi}.txt", "Metin (*.txt)")
        if not dosya: return
        try:
            self._ctrl.txt_delik_raporu_kaydet(dosya, cinsi)
            toast(self, tr("msg_delik_txt_kaydedildi"), "success")
        except Exception as e:
            QMessageBox.critical(self, tr("msg_hata"), tr("msg_delik_kayit_hata", e=str(e)))


def _tablo_item(text: str) -> QTableWidgetItem:
    item = QTableWidgetItem(text)
    item.setTextAlignment(int(Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignVCenter))
    return item
