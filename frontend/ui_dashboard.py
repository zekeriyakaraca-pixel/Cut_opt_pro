"""
frontend/ui_dashboard.py — Dashboard & İstatistikler Sayfası (v2)
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QFrame, QPushButton, QSizePolicy
)
from PySide6.QtCore import Qt, Signal, QThread
from PySide6.QtGui import QFont, QColor, QPainter
from PySide6.QtCharts import QChart, QChartView, QBarSet, QBarSeries, QBarCategoryAxis, QValueAxis

from backend.config import RENKLER
from backend.core.business.stats_service import StatsService, ProjeIstatistikleri
from backend.i18n import tr
from frontend.widgets import qt_btn, toast
from frontend.state.signals import get_signals


class _StatsWorker(QThread):
    """İstatistik hesaplamayı ana thread'i bloklamadan arka planda çalıştırır."""
    tamamlandi = Signal(object)   # ProjeIstatistikleri veya None
    hatali     = Signal(str)

    def __init__(self, data: dict, son_sonuclar):
        super().__init__()
        self._data = data
        self._son_sonuclar = son_sonuclar

    def run(self):
        try:
            stats = StatsService().hesapla(self._data, self._son_sonuclar)
            self.tamamlandi.emit(stats)
        except Exception as exc:
            self.hatali.emit(str(exc))


class DashboardPage(QWidget):
    """Dashboard sayfası - proje istatistikleri ve grafikler."""

    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self._stats_service = StatsService()
        self._signals = get_signals()
        self._worker: _StatsWorker | None = None   # aktif worker referansı
        self._build()
        self._connect_signals()
        # İlk yükleme
        self.refresh()

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 22, 28, 16)
        layout.setSpacing(16)

        # Başlık ve yenile butonu
        header = QHBoxLayout()
        self._baslik_lbl = QLabel(f"📊  {tr('dashboard_baslik')}")
        self._baslik_lbl.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        self._baslik_lbl.setStyleSheet(f"color: {RENKLER['text']};")
        header.addWidget(self._baslik_lbl)

        header.addStretch()

        self._yenile_btn = qt_btn(self, tr("btn_yenile"), self.refresh, RENKLER["accent"])
        header.addWidget(self._yenile_btn)

        layout.addLayout(header)

        # Metrik kartları (4 sütun)
        self.metrik_grid = QGridLayout()
        self.metrik_grid.setSpacing(12)

        self.metrik_kartlari = {}
        self._metrik_baslik_lbller = {}  # retranslate için sakla
        metrikler = [
            ("stok_cubuk", tr("metrik_stok_cubuk"), "0"),
            ("parca_sayi", tr("metrik_parca_sayisi"), "0"),
            ("verimlilik", tr("metrik_ort_verimlilik"), "0%"),
            ("fire_orani", tr("metrik_fire_orani"), "0%"),
        ]

        for i, (key, baslik_text, varsayilan) in enumerate(metrikler):
            row, col = i // 2, i % 2
            kart, baslik_lbl = self._metrik_karti_olustur(baslik_text, varsayilan)
            self.metrik_kartlari[key] = kart
            self._metrik_baslik_lbller[key] = baslik_lbl
            self.metrik_grid.addWidget(kart, row, col)

        layout.addLayout(self.metrik_grid)

        # Profil Dağılımı Grafiği
        self._grafik_baslik_lbl = QLabel(tr("grafik_profil_dagilimi"))
        self._grafik_baslik_lbl.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        self._grafik_baslik_lbl.setStyleSheet(f"color: {RENKLER['text']};")
        layout.addWidget(self._grafik_baslik_lbl)

        self.chart_view = self._grafik_olustur()
        layout.addWidget(self.chart_view)

        # Alt bilgi
        self.alt_bilgi_lbl = QLabel(tr("istatistik_guncelleniyor"))
        self.alt_bilgi_lbl.setStyleSheet(f"color: {RENKLER['text2']}; font-size: 8pt;")
        layout.addWidget(self.alt_bilgi_lbl)

    def _metrik_karti_olustur(self, baslik: str, deger: str):
        """Tek bir metrik kartı oluşturur. (baslik_lbl, kart) döndürür."""
        kart = QFrame()
        kart.setStyleSheet(f"""
            QFrame {{
                background: {RENKLER['surface']};
                border-radius: 8px;
                border: 1px solid {RENKLER['border']};
            }}
        """)
        kart.setMinimumHeight(100)

        layout = QVBoxLayout(kart)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(6)

        # Başlık
        baslik_lbl = QLabel(baslik)
        baslik_lbl.setStyleSheet(f"color: {RENKLER['text2']}; font-size: 9pt;")
        layout.addWidget(baslik_lbl)

        # Değer
        deger_lbl = QLabel(deger)
        deger_lbl.setFont(QFont("Segoe UI", 22, QFont.Weight.Bold))
        deger_lbl.setStyleSheet(f"color: {RENKLER['accent2']};")
        deger_lbl.setProperty("deger_label", True)  # Güncelleme için
        layout.addWidget(deger_lbl)

        layout.addStretch()
        return kart, baslik_lbl

    def _grafik_olustur(self) -> QChartView:
        """Profil dağılımı bar grafiğini oluşturur."""
        # Boş grafik oluştur
        self.chart = QChart()
        self.chart.setTitle("")
        self.chart.setAnimationOptions(QChart.AnimationOption.SeriesAnimations)
        self.chart.setBackgroundBrush(QColor(RENKLER['surface']))
        self.chart.setTitleBrush(QColor(RENKLER['text']))

        chart_view = QChartView(self.chart)
        chart_view.setRenderHint(QPainter.RenderHint.Antialiasing)
        chart_view.setMinimumHeight(300)

        return chart_view

    def _grafik_guncelle(self, profil_dagilimi: dict):
        """Bar grafiğini günceller."""
        self.chart.removeAllSeries()
        for axis in self.chart.axes():
            self.chart.removeAxis(axis)

        if not profil_dagilimi:
            return

        # Top 10 profili al (adet'e göre sıralı)
        sorted_profiller = sorted(profil_dagilimi.items(), key=lambda x: x[1], reverse=True)[:10]

        if not sorted_profiller:
            return

        # Bar set oluştur
        bar_set = QBarSet("Adet")
        bar_set.setColor(QColor(RENKLER['accent']))

        profil_isimleri = []
        for profil, adet in sorted_profiller:
            bar_set.append(adet)
            profil_isimleri.append(profil)

        # Bar series
        series = QBarSeries()
        series.append(bar_set)

        self.chart.addSeries(series)

        # X ekseni (profil isimleri)
        axis_x = QBarCategoryAxis()
        axis_x.append(profil_isimleri)
        axis_x.setLabelsColor(QColor(RENKLER['text']))
        self.chart.addAxis(axis_x, Qt.AlignmentFlag.AlignBottom)
        series.attachAxis(axis_x)

        # Y ekseni (adet)
        axis_y = QValueAxis()
        axis_y.setRange(0, max(adet for _, adet in sorted_profiller) * 1.1)
        axis_y.setLabelsColor(QColor(RENKLER['text']))
        self.chart.addAxis(axis_y, Qt.AlignmentFlag.AlignLeft)
        series.attachAxis(axis_y)

        self.chart.legend().setVisible(False)

    def _connect_signals(self):
        """Sinyalleri bağla - veri değiştiğinde otomatik yenile."""
        self._signals.stok_degisti.connect(self.refresh)
        self._signals.parca_degisti.connect(self.refresh)
        self._signals.optimizasyon_tamamlandi.connect(self.refresh)

    def refresh(self):
        """İstatistik hesaplamayı arka plan thread'inde başlat."""
        if self._worker and self._worker.isRunning():
            return   # önceki hesaplama bitmeden yeni başlatma
        son_sonuclar = self.app.data.get("son_sonuclar")
        self._worker = _StatsWorker(dict(self.app.data), son_sonuclar)
        self._worker.tamamlandi.connect(self._on_stats_ready)
        self._worker.hatali.connect(self._on_stats_error)
        self._worker.start()

    def _on_stats_ready(self, stats: ProjeIstatistikleri):
        """Worker tamamlandığında ana thread'de UI'yi güncelle."""
        son_sonuclar = self.app.data.get("son_sonuclar")
        # Metrik kartlarını güncelle
        self._metrik_guncelle("stok_cubuk", f"{stats.toplam_stok_cubuk}")
        self._metrik_guncelle("parca_sayi", f"{stats.toplam_parca}")
        self._metrik_guncelle("verimlilik", f"{stats.ortalama_verimlilik:.1f}%")
        self._metrik_guncelle("fire_orani", f"{stats.fire_orani:.1f}%")

        # Profil dağılımı grafiğini güncelle
        self._grafik_guncelle(stats.profil_dagilimi)

        # Alt bilgi
        from datetime import datetime
        if son_sonuclar:
            self.alt_bilgi_lbl.setText(
                f"Son güncelleme: {datetime.now().strftime('%H:%M:%S')} | "
                f"Toplam {stats.toplam_parca_adet} adet parça | "
                f"Fire: {stats.toplam_fire_mm:,} mm"
            )
            self.alt_bilgi_lbl.setStyleSheet(f"color: {RENKLER['text2']}; font-size: 8pt;")
        else:
            self.alt_bilgi_lbl.setText(
                f"Son güncelleme: {datetime.now().strftime('%H:%M:%S')} | "
                f"{tr('toplam_parca_kalemi', n=stats.toplam_parca)} | "
                f"⚠️ {tr('optimizasyon_bekleniyor')}"
            )
            self.alt_bilgi_lbl.setStyleSheet(f"color: {RENKLER['orange']}; font-size: 8pt;")

        # Sinyal gönder
        self._signals.istatistik_guncellendi.emit({
            "toplam_stok": stats.toplam_stok_cubuk,
            "toplam_parca": stats.toplam_parca,
            "verimlilik": stats.ortalama_verimlilik,
            "fire_orani": stats.fire_orani,
        })

    def _on_stats_error(self, mesaj: str):
        """Worker hata verdiğinde UI'yi bilgilendir."""
        self.alt_bilgi_lbl.setText(f"{tr('msg_hata')}: {mesaj}")
        self.alt_bilgi_lbl.setStyleSheet(f"color: {RENKLER['danger']}; font-size: 8pt;")

    def _metrik_guncelle(self, key: str, yeni_deger: str):
        """Bir metrik kartının değerini günceller."""
        kart = self.metrik_kartlari.get(key)
        if not kart:
            return

        # Kart içindeki değer label'ını bul
        for child in kart.findChildren(QLabel):
            if child.property("deger_label"):
                child.setText(yeni_deger)
                break

    def cleanup(self):
        """Global sinyallerden çıkar — sayfa kapatılırken çağrılır."""
        try:
            self._signals.stok_degisti.disconnect(self.refresh)
            self._signals.parca_degisti.disconnect(self.refresh)
            self._signals.optimizasyon_tamamlandi.disconnect(self.refresh)
        except RuntimeError:
            pass
        if self._worker and self._worker.isRunning():
            self._worker.quit()
            self._worker.wait(500)

    def retranslate(self):
        """Dil değiştiğinde tüm sabit metinleri günceller."""
        self._baslik_lbl.setText(f"📊  {tr('dashboard_baslik')}")
        self._yenile_btn.setText(tr("btn_yenile"))
        self._grafik_baslik_lbl.setText(tr("grafik_profil_dagilimi"))

        # Metrik başlıkları
        for key, i18n_key in [
            ("stok_cubuk", "metrik_stok_cubuk"),
            ("parca_sayi", "metrik_parca_sayisi"),
            ("verimlilik", "metrik_ort_verimlilik"),
            ("fire_orani", "metrik_fire_orani"),
        ]:
            lbl = self._metrik_baslik_lbller.get(key)
            if lbl:
                lbl.setText(tr(i18n_key))
