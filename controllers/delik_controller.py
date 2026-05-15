"""
controllers/delik_controller.py
=================================
Optimizasyon sonucu ile parça delik verilerini birleştirir.
Her çubukta hangi deliklerin hangi mutlak koordinatta olduğunu hesaplar.
PDF (3 Görünüş çizimli) ve TXT delik planı raporları üretir.
"""

from pathlib import Path
from datetime import datetime
from backend.log import log


class DelikController:
    def __init__(self, app_data: dict, optimizasyon_sonucu: dict | None = None):
        self._data     = app_data
        self._sonuclar = optimizasyon_sonucu or {}
        self._fire_payi = int((app_data.get("ayarlar") or {}).get("fire_payi", 3))
        self._parca_map: dict[str, dict] = {
            p.get("poz", ""): p for p in app_data.get("parcalar", [])
        }

    def profil_listesi(self) -> list[str]:
        delikli_cinsi = {
            p.get("cinsi", "") for p in self._data.get("parcalar", []) if p.get("delikler")
        }
        return sorted(delikli_cinsi)

    def tum_profiller(self) -> list[str]:
        return sorted(self._sonuclar.keys())

    def cubuk_delik_listesi(self, cinsi: str) -> list[dict]:
        profil_sonuclar = self._sonuclar.get(cinsi, [])
        sonuc = []

        for ks in profil_sonuclar:
            cubuk_entry = {
                "cubuk_no":   ks.get("cubuk_no", 0),
                "stok_boyu":  ks.get("stok_boyu", 0),
                "verimlilik": ks.get("verimlilik", 0.0),
                "kesimler":   [],
            }
            offset = 0
            for item in ks.get("kesimler", []):
                if isinstance(item, (list, tuple)):
                    uzunluk = item[0] if len(item) > 0 else 0
                    poz = item[1] if len(item) > 1 else ""
                elif isinstance(item, dict):
                    uzunluk = item.get("uzunluk", 0)
                    poz = item.get("poz", "")
                else:
                    continue

                parca = self._parca_map.get(str(poz), {})
                delikler_raw = parca.get("delikler", [])
                delikler = []
                for d in delikler_raw:
                    x_rel = float(d.get("x", 0)) if isinstance(d, dict) else float(getattr(d, "x", 0))
                    delikler.append({
                        "yuzey": d.get("yuzey") if isinstance(d, dict) else getattr(d, "yuzey", "v"),
                        "x":     x_rel,
                        "y":     float(d.get("y") if isinstance(d, dict) else getattr(d, "y", 0)),
                        "cap":   float(d.get("cap") if isinstance(d, dict) else getattr(d, "cap", 0)),
                        # x_abs = parça başlangıcı (offset) + parça içi rölatif konum
                        "x_abs": round(offset + x_rel, 2),
                        "poz":   poz,
                    })
                bitis = offset + int(uzunluk)
                cubuk_entry["kesimler"].append({
                    "poz":             poz,
                    "offset":          offset,          # parça başlangıç (mm)
                    "bitis":           bitis,           # parça bitiş (mm)
                    "uzunluk":         int(uzunluk),
                    "fire_payi":       self._fire_payi, # bu parça sonrası kesim payı
                    "kesim_payi_bitis": bitis + self._fire_payi,  # kesim bölgesi sonu
                    "delikler":        delikler,
                })
                offset = bitis + self._fire_payi

            sonuc.append(cubuk_entry)
        return sonuc

    def toplam_delik_sayisi(self, cinsi: str) -> int:
        return sum(len(k["delikler"]) for c in self.cubuk_delik_listesi(cinsi) for k in c["kesimler"])

    def txt_delik_raporu_kaydet(self, dosya_yolu: str, cinsi: str) -> None:
        proje = self._data.get("proje", {})
        proje_ismi = proje.proje_ismi if hasattr(proje, "proje_ismi") else proje.get("proje_ismi", "")

        satirlar = [
            "=" * 60,
            f"  DELİK PLANI — {cinsi}",
            f"  Proje : {proje_ismi}",
            f"  Tarih : {datetime.now().strftime('%d.%m.%Y %H:%M')}",
            "=" * 60,
        ]

        for cubuk in self.cubuk_delik_listesi(cinsi):
            satirlar.append("")
            satirlar.append(f"ÇUBUK #{cubuk['cubuk_no']}  (Stok: {cubuk['stok_boyu']} mm  Verim: {cubuk['verimlilik']:.1f}%)")
            satirlar.append("-" * 60)
            satirlar.append(f"{'Poz':<10} {'Ofset':>8} {'X-Abs':>9} {'Y':>8} {'Çap':>7} {'Yüzey':<6}")
            satirlar.append("-" * 60)
            for kesim in cubuk["kesimler"]:
                for d in kesim["delikler"]:
                    satirlar.append(f"{d['poz']:<10} {kesim['offset']:>8} {d['x_abs']:>9.2f} {d['y']:>8.2f} {d['cap']:>7.2f} {d['yuzey']:<6}")
            if not any(k["delikler"] for k in cubuk["kesimler"]):
                satirlar.append("  (Bu çubukta delikli parça yok)")

        satirlar.append("")
        satirlar.append("=" * 60)
        Path(dosya_yolu).write_text("\n".join(satirlar), encoding="utf-8")
        log.info(f"Delik raporu kaydedildi: {dosya_yolu}")

    def _get_profil_detay(self, cinsi: str) -> dict:
        for p in self._data.get("parcalar", []):
            if p.get("cinsi") == cinsi and p.get("profil_detay"):
                return p["profil_detay"]
        return {"yukseklik": 120, "flans_genislik": 60}

    def _ciz_3_gorunus(self, uzunluk: float, profil_detay: dict, delikler: list[dict], is_parca: bool,
                       kesimler: list[dict] | None = None):
        from reportlab.graphics.shapes import Drawing, Rect, Circle, Line, String, Group as GrpShape
        from reportlab.lib.colors import HexColor
        from reportlab.lib.units import mm

        # ── Boyutlar ────────────────────────────────────────────────
        Y_MARGIN = 14 * mm          # Sol kenar: Y ekseni etiketleri için alan
        DRAW_W   = 160 * mm         # Delik çizimi için net genişlik
        PAGE_W   = DRAW_W + Y_MARGIN

        H_prof  = float(profil_detay.get("yukseklik", 120))
        B_flans = float(profil_detay.get("flans_genislik", 60))

        # ── Dinamik zoom (uzunluğa göre scale_x) ───────────────────
        # Kısa eleman → büyük ölçek; uzun eleman → küçük ölçek
        uzunluk = max(uzunluk, 1)
        scale_x = DRAW_W / uzunluk   # tam sığdır

        # Y ekseninde görünüş yükseklikleri
        scale_y_front  = (20 * mm) / max(H_prof, 1)
        scale_y_flange = (12 * mm) / max(B_flans, 1)

        h_top   = max(B_flans * scale_y_flange, 6 * mm)
        h_front = max(H_prof  * scale_y_front,  12 * mm)
        h_bot   = max(B_flans * scale_y_flange, 6 * mm)
        gap     = 16 * mm    # dikey X etiketleri için genişletildi

        # ── Adaptif X-etiket font boyutu (delik yoğunluğu) ───────────
        n_delik = max(len(delikler), 1)
        alan_per_delik = (DRAW_W / mm) / n_delik
        if alan_per_delik > 50:
            font_x = 6.0
        elif alan_per_delik > 25:
            font_x = 5.0
        elif alan_per_delik > 12:
            font_x = 4.0
        else:
            font_x = 3.5   # minimum — dikey yazılınca daha okunur

        font_y = 4.5   # Y ekseni etiket fontu

        # ── Çizim alanı ─────────────────────────────────────────
        total_H = h_top + gap + h_front + gap + h_bot + 22 * mm
        d = Drawing(PAGE_W, total_H)

        y_cursor = total_H - 6 * mm

        CLR_FILL   = HexColor("#f0f4f8")
        CLR_BORDER = HexColor("#1e3a5f")
        CLR_HOLE   = HexColor("#1e90d4")
        CLR_HOLE_S = HexColor("#0d1321")
        CLR_TICK_X = HexColor("#34d399")   # yeşil — X ölçü tiki
        CLR_TICK_Y = HexColor("#f59e0b")   # turuncu — Y ölçü tiki
        CLR_TXT    = HexColor("#6b82a0")
        CLR_TITLE  = HexColor("#1e3a5f")
        CLR_KESIM  = HexColor("#e53e3e")   # kırmızı — poz sınırı
        CLR_FIRE   = HexColor("#fef2f2")   # açık kırmızı — kesim payı alanı

        def draw_view(title: str, view_id: str, rect_h: float,
                      y_total: float, scale_y: float):
            nonlocal y_cursor
            y_cursor -= rect_h

            # Dikdörtgen (Y_MARGIN'den başlar)
            d.add(Rect(Y_MARGIN, y_cursor, DRAW_W, rect_h,
                       fillColor=CLR_FILL, strokeColor=CLR_BORDER, strokeWidth=0.5))
            # Başlık
            d.add(String(Y_MARGIN, y_cursor + rect_h + 1 * mm, title,
                         fontSize=7, fillColor=CLR_TITLE, fontName="Helvetica-Bold"))

            # ── Y ekseni çizgisi (sol kenar) ─────────────────────────
            d.add(Line(Y_MARGIN - 3*mm, y_cursor,
                       Y_MARGIN - 3*mm, y_cursor + rect_h,
                       strokeColor=CLR_TICK_Y, strokeWidth=0.6))

            # Y=0 alt tik + etiket
            d.add(Line(Y_MARGIN - 5*mm, y_cursor,
                       Y_MARGIN - 2*mm, y_cursor,
                       strokeColor=CLR_TICK_Y, strokeWidth=0.5))
            d.add(String(0.5*mm, y_cursor - 0.5*mm, "0",
                         fontSize=font_y, fillColor=CLR_TXT, fontName="Helvetica"))

            # Y=y_total üst tik + etiket
            d.add(Line(Y_MARGIN - 5*mm, y_cursor + rect_h,
                       Y_MARGIN - 2*mm, y_cursor + rect_h,
                       strokeColor=CLR_TICK_Y, strokeWidth=0.5))
            d.add(String(0.5*mm, y_cursor + rect_h - 0.5*mm, f"{y_total:.0f}",
                         fontSize=font_y, fillColor=CLR_TXT, fontName="Helvetica"))

            # ── Kesim bölgeleri (parça sınırları) ────────────────────
            if kesimler:
                for i, k in enumerate(kesimler):
                    bas = k.get("offset", 0)
                    bit = k.get("bitis", bas + k.get("uzunluk", 0))
                    fp  = k.get("fire_payi", 0)
                    poz_lbl = str(k.get("poz", ""))

                    x_bas = Y_MARGIN + bas * scale_x
                    x_bit = Y_MARGIN + bit * scale_x

                    # Parça başlangıç ve bitiş — kırmızı dikey çizgi
                    d.add(Line(x_bas, y_cursor, x_bas, y_cursor + rect_h,
                               strokeColor=CLR_KESIM, strokeWidth=0.8))
                    d.add(Line(x_bit, y_cursor, x_bit, y_cursor + rect_h,
                               strokeColor=CLR_KESIM, strokeWidth=0.8))
                    # Poz etiketi (parçanın üst sol köşesine)
                    d.add(String(x_bas + 0.5*mm, y_cursor + rect_h - 3*mm,
                                 poz_lbl, fontSize=4.5,
                                 fillColor=CLR_KESIM, fontName="Helvetica-Bold"))
                    # Kesim payı taralı bölge (son parçada yok)
                    if fp > 0 and i < len(kesimler) - 1:
                        d.add(Rect(x_bit, y_cursor, fp * scale_x, rect_h,
                                   fillColor=CLR_FIRE, strokeColor=CLR_FIRE, strokeWidth=0))

            # ── Delikler ─────────────────────────────────────────────
            for hole in delikler:
                if hole.get("yuzey") != view_id:
                    continue

                x_raw = hole.get("x_abs", hole.get("x", 0))
                y_raw = hole.get("y", 0)
                cap   = hole.get("cap", 14)

                hx     = Y_MARGIN + x_raw * scale_x
                r_hole = max((cap / 2) * scale_y, 1 * mm)

                # Y oranı: 0 = alt kenar, y_total = üst kenar
                y_pct = y_raw / y_total if y_total else 0.5
                cy = y_cursor + y_pct * rect_h

                # Delik çemberi
                d.add(Circle(hx, cy, r_hole,
                             fillColor=CLR_HOLE, strokeColor=CLR_HOLE_S, strokeWidth=0.3))

                # X ölçü tiki (alt kenar altına)
                d.add(Line(hx, y_cursor - 1*mm, hx, y_cursor - 4*mm,
                           strokeColor=CLR_TICK_X, strokeWidth=0.5))
                # X etiketi dikey (90° saat yönünde — yukarıdan aşağıya okunur)
                x_str = String(0, 0, f"{x_raw:.1f}",
                               fontSize=font_x, fillColor=CLR_TXT, fontName="Helvetica")
                x_grp = GrpShape(x_str)
                x_grp.transform = (0, -1, 1, 0, hx + font_x * 0.3 * mm, y_cursor - 5*mm)
                d.add(x_grp)

                # Y ölçü tiki (sol kenar soluna)
                d.add(Line(Y_MARGIN - 1*mm, cy,
                           Y_MARGIN - 5*mm, cy,
                           strokeColor=CLR_TICK_Y, strokeWidth=0.5))
                d.add(String(0.5*mm, cy - 0.5*mm, f"{y_raw:.1f}",
                             fontSize=font_y, fillColor=CLR_TXT, fontName="Helvetica"))

            y_cursor -= gap


        draw_view("Üst Flanş (o)", "o", h_top,   B_flans, scale_y_flange)
        draw_view("Gövde (v)",     "v", h_front, H_prof,  scale_y_front)
        draw_view("Alt Flanş (u)", "u", h_bot,   B_flans, scale_y_flange)

        return d

    def pdf_delik_karti_kaydet(self, dosya_yolu: str, cinsi: str) -> None:
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.lib import colors
            from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import mm
        except ImportError:
            raise ImportError("ReportLab kurulu değil: pip install reportlab")

        proje = self._data.get("proje", {})
        proje_ismi = proje.proje_ismi if hasattr(proje, "proje_ismi") else proje.get("proje_ismi", "")

        doc = SimpleDocTemplate(dosya_yolu, pagesize=A4, leftMargin=15*mm, rightMargin=15*mm, topMargin=15*mm, bottomMargin=15*mm)
        styles = getSampleStyleSheet()
        baslik_style = ParagraphStyle("baslik", parent=styles["Heading1"], fontSize=14, textColor=colors.HexColor("#1e90d4"))
        alt_baslik_style = ParagraphStyle("altbaslik", parent=styles["Heading2"], fontSize=10, textColor=colors.HexColor("#56c8f5"))
        story = []

        story.append(Paragraph(f"KESİM PLANI BAZLI DELİK KARTI — {cinsi}", baslik_style))
        story.append(Paragraph(f"Proje: {proje_ismi}  |  Tarih: {datetime.now().strftime('%d.%m.%Y %H:%M')}", styles["Normal"]))
        story.append(Spacer(1, 6*mm))

        profil_detay = self._get_profil_detay(cinsi)

        for cubuk in self.cubuk_delik_listesi(cinsi):
            story.append(Paragraph(f"ÇUBUK #{cubuk['cubuk_no']}  —  Stok: {cubuk['stok_boyu']} mm  |  Verim: {cubuk['verimlilik']:.1f}%", alt_baslik_style))
            
            # Tüm delikleri topla
            tum_delikler = []
            tablo_veri = [["Poz", "Ofset (mm)", "X-Abs (mm)", "Y (mm)", "Çap (mm)", "Yüzey"]]
            for kesim in cubuk["kesimler"]:
                for d in kesim["delikler"]:
                    tum_delikler.append(d)
                    tablo_veri.append([d["poz"], str(kesim["offset"]), f"{d['x_abs']:.2f}", f"{d['y']:.2f}", f"{d['cap']:.2f}", d["yuzey"].upper()])
            
            if len(tablo_veri) == 1:
                tablo_veri.append(["(Bu çubukta delikli parça yok)", "", "", "", "", ""])

            # 3 Görünüş Çizimi
            if tum_delikler:
                cizim = self._ciz_3_gorunus(
                    cubuk['stok_boyu'], profil_detay, tum_delikler, False,
                    kesimler=cubuk["kesimler"]   # parça sınırları ve kesim payı
                )
                story.append(cizim)
                story.append(Spacer(1, 2*mm))

            tbl = Table(tablo_veri, colWidths=[28*mm, 25*mm, 27*mm, 22*mm, 22*mm, 18*mm])
            tbl.setStyle(TableStyle([
                ("BACKGROUND",  (0, 0), (-1, 0),  colors.HexColor("#1e3a5f")),
                ("TEXTCOLOR",   (0, 0), (-1, 0),  colors.white),
                ("FONTNAME",    (0, 0), (-1, 0),  "Helvetica-Bold"),
                ("FONTSIZE",    (0, 0), (-1, -1), 8),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#f0f4f8"), colors.white]),
                ("GRID",        (0, 0), (-1, -1), 0.5, colors.HexColor("#c0ccd8")),
                ("ALIGN",       (1, 1), (-1, -1), "RIGHT"),
                ("PADDING",     (0, 0), (-1, -1), 4),
            ]))
            story.append(tbl)
            story.append(Spacer(1, 6*mm))

        doc.build(story)
        log.info(f"Kesim Planı Delik kartı PDF kaydedildi: {dosya_yolu}")

    def pdf_parca_delik_plani_kaydet(self, dosya_yolu: str, cinsi: str) -> None:
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.lib import colors
            from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import mm
        except ImportError:
            raise ImportError("ReportLab kurulu değil: pip install reportlab")

        proje = self._data.get("proje", {})
        proje_ismi = proje.proje_ismi if hasattr(proje, "proje_ismi") else proje.get("proje_ismi", "")

        doc = SimpleDocTemplate(dosya_yolu, pagesize=A4, leftMargin=15*mm, rightMargin=15*mm, topMargin=15*mm, bottomMargin=15*mm)
        styles = getSampleStyleSheet()
        baslik_style = ParagraphStyle("baslik", parent=styles["Heading1"], fontSize=14, textColor=colors.HexColor("#1e90d4"))
        alt_baslik_style = ParagraphStyle("altbaslik", parent=styles["Heading2"], fontSize=10, textColor=colors.HexColor("#56c8f5"))
        story = []

        story.append(Paragraph(f"PARÇA BAZLI DELİK PLANI — {cinsi}", baslik_style))
        story.append(Paragraph(f"Proje: {proje_ismi}  |  Tarih: {datetime.now().strftime('%d.%m.%Y %H:%M')}", styles["Normal"]))
        story.append(Spacer(1, 6*mm))

        profil_detay = self._get_profil_detay(cinsi)

        # Cins ile eşleşen ve deliği olan parçaları bul
        parcalar = [p for p in self._data.get("parcalar", []) if p.get("cinsi") == cinsi and p.get("delikler")]
        
        for i, parca in enumerate(parcalar):
            poz = parca.get("poz", "")
            uzunluk = parca.get("uzunluk", 1000)
            delikler = parca.get("delikler", [])
            
            # x'i x_abs olarak set et (cizim fonksiyonu uyumluluğu için)
            islenmis_delikler = []
            for d in delikler:
                nd = dict(d)
                nd["x_abs"] = d.get("x", 0)
                islenmis_delikler.append(nd)

            story.append(Paragraph(f"POZ: {poz}  —  Uzunluk: {uzunluk} mm", alt_baslik_style))
            
            cizim = self._ciz_3_gorunus(uzunluk, profil_detay, islenmis_delikler, True)
            story.append(cizim)
            story.append(Spacer(1, 2*mm))

            tablo_veri = [["X (mm)", "Y (mm)", "Çap (mm)", "Yüzey"]]
            for d in islenmis_delikler:
                tablo_veri.append([f"{d['x_abs']:.2f}", f"{d['y']:.2f}", f"{d['cap']:.2f}", d["yuzey"].upper()])
            
            tbl = Table(tablo_veri, colWidths=[30*mm, 30*mm, 30*mm, 20*mm])
            tbl.setStyle(TableStyle([
                ("BACKGROUND",  (0, 0), (-1, 0),  colors.HexColor("#1e3a5f")),
                ("TEXTCOLOR",   (0, 0), (-1, 0),  colors.white),
                ("FONTNAME",    (0, 0), (-1, 0),  "Helvetica-Bold"),
                ("FONTSIZE",    (0, 0), (-1, -1), 8),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#f0f4f8"), colors.white]),
                ("GRID",        (0, 0), (-1, -1), 0.5, colors.HexColor("#c0ccd8")),
                ("ALIGN",       (0, 1), (-1, -1), "RIGHT"),
                ("PADDING",     (0, 0), (-1, -1), 4),
            ]))
            story.append(tbl)
            story.append(Spacer(1, 8*mm))
            
            # Sayfa kırılımı (opsiyonel - çok kalabalıksa her 3 parçada bir)
            if (i + 1) % 4 == 0:
                story.append(PageBreak())

        if not parcalar:
            story.append(Paragraph("Bu profilde delikli parça bulunamadı.", styles["Normal"]))

        doc.build(story)
        log.info(f"Parça Bazlı Delik planı PDF kaydedildi: {dosya_yolu}")
