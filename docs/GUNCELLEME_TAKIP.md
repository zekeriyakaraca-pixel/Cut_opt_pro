# CutOpt Pro — Güncelleme Takip Dosyası

> Son güncelleme: 24.03.2026

---

## Sürüm Haritası

| Sürüm | Kapsam | Durum |
|-------|--------|-------|
| v1.0 | İlk modüler yapı (Tkinter) | ✅ Yayınlandı |
| v1.1 | Kritik hata düzeltmeleri | ✅ Tamamlandı |
| v1.2 | Algoritma iyileştirmeleri | ✅ Tamamlandı |
| v2.0 | Qt geçişi + UI + Özellikler | ✅ Tamamlandı |
| v2.1 | Kod kalitesi + Veri katmanı | ✅ Tamamlandı |
| v2.2 | Profil veritabanı genişletme | ✅ Tamamlandı |
| v2.3 | Çoklu proje desteği | ✅ Tamamlandı |
| v2.4 | Faz 1-3 Tamamlandı (Faz C UI dahil), Faz D Kısmen Tamamlandı | 🔄 Devam Ediyor |
| v2.5 | Faz D Tamamlanıyor (D2 Cache, D1 Bildirim Geçmişi) | 📋 Planlandı |

---

## 1️⃣ v1.1 Kritik Hata Düzeltmeleri  ✅ 10/10

Tüm maddeler tamamlandı (JSON atomik yazma, doğrulama, senkronizasyon, log, yedek).

---

## 2️⃣ v1.1.x Stabilite  ✅ 2/2

Otomatik yedekleme, parça–stok uyumsuzluk uyarısı.

---

## 3️⃣ v1.2 Algoritma  ✅ 3/3

Operatör kesim kartı, min_fire, stok öncelik stratejisi (3 mod).

---

## 4️⃣ v2.0 Özellikler  ✅ 5/7

| # | Madde | Durum | Notlar |
|---|-------|-------|--------|
| A4 | Profesyonel Algoritma Motoru | ✅ | GA + CG/LP + B&B + Greedy |
| V1 | Kesim planı görselleştirme | ✅ | QPainter tabanlı (Qt) |
| V2 | PDF kesim kartı | ✅ | 3 PDF türü (Kesim Kartı, Malzeme, Görsel) + QR kod |
| V3 | Maliyet hesabı | ✅ | Fiyat alanı, maliyet kartı, Excel sütunu |
| V4 | Tablo inline düzenleme | ✅ | QStyledItemDelegate (Qt) |
| V5 | Undo/Redo | ✅ | QUndoStack, 50 adım geçmiş, Ctrl+Z/Y |
| V7 | Çoklu proje desteği | ✅ | projeler/ klasörü, ProjelerDlg, migrate |

---

## 5️⃣ v2.1 Kod Kalitesi  ✅ Tamamlandı

| Madde | Durum | Detay |
|-------|-------|-------|
| Hata yönetimi | ✅ | 14 fonksiyonda try/except eksikliği giderildi |
| Controller katmanı | ✅ | GUI → Controller → Backend mimarisi |
| StokController | ✅ | stok_ekle/sil/guncelle/temizle/excel |
| ParcaController | ✅ | parca_ekle/sil/guncelle/temizle/excel |
| OptimizasyonController | ✅ | optimize/rapor/kaydet/stok_guncelle |
| YedekController | ✅ | yedek_al/listele/geri_yukle |
| Property setter'lar | ✅ | _son_sonuclar/_son_fire vb. setter eklendi |
| sync_stok import | ✅ | qt_optimizasyon'da eksik import düzeltildi |

---

## 6️⃣ v2.2 UI İyileştirmeleri  ✅ Tamamlandı

| Madde | Durum | Detay |
|-------|-------|-------|
| QPainter vektör logo | ✅ | PNG bağımlılığı kaldırıldı |
| SVG ikon butonlar | ✅ | qt_action_btn Stil E (Sil/Temizle) |
| Onay dialogu yeniden tasarım | ✅ | Kompakt grid, yan yana stok/seçim |
| Standart boy — profil tipine göre | ✅ | CHS:6/12m, L:6/9/12m, RHS:6/9/12m |
| Stoksuz liste grid düzeni | ✅ | QGridLayout — dikey alan %50 azaldı |
| Bölme önerisi dialogu | ✅ | İki bağımsız giriş, canlı kontrol |
| Bölme sırası düzeltme | ✅ | Onay dialogu SONRA, gerçek std_boy ile |
| Bölme max_boy düzeltme | ✅ | min() hatası → her profil kendi max_boy |
| Dialog MaxHeight kaldırıldı | ✅ | Scroll area ile özgürce boyutlanır |

---

## 7️⃣ v2.2 Profil Veritabanı  ✅ Tamamlandı

| Madde | Durum | Detay |
|-------|-------|-------|
| 210 → 509 profil | ✅ | 17 tip, tam aralıklar |
| IPEA serisi eklendi | ✅ | 15 profil (hafif IPE) |
| UAP serisi eklendi | ✅ | 8 profil (hat/kanal) |
| T Profil eklendi | ✅ | 12 profil |
| Eşit olmayan köşebent | ✅ | 15 profil |
| RHS kare tam aralık | ✅ | 20x20'den 300x300'e |
| RHS dikdörtgen tam aralık | ✅ | 44 profil |
| CHS tam EN10210 serisi | ✅ | 21.3'ten 508'e |
| Lama genişletildi | ✅ | 15x3'ten 300x20'ye |
| Çubuk genişletildi | ✅ | Ø6-Ø100 RD, 10x10-100x100 SQ |
| Levha genişletildi | ✅ | t=2'den t=80'e |
| normalize_kod() | ✅ | x/X/* ve virgüllü ondalık normalizasyonu |
| Excel'de profil tanıma | ✅ | CHS42,4*2,6 → CHS42.4x2.6 otomatik |
| TIP_SIRASI güncellendi | ✅ | 17 tip sıralı combobox |

---

## 8️⃣ Dosya Yapısı (Aktif — v2.4)

```
kesim_qt_build/
├── main.py                       (1438 satır) Ana pencere, sidebar, proje yönetimi
├── profil_database.json          (986 profil, 25 tip)
├── app_config.json               Tema, aktif proje ayarları
├── backend/
│   ├── config.py                 normalize_kod, profil_tip_belirle, STANDART_BOYLAR
│   ├── algoritma.py              GA + CG/LP + B&B + Greedy
│   ├── excel_io.py               6 sayfalı Excel + grafikler + maliyet analizi
│   ├── dogrula.py                profil doğrulama + karakter filtresi
│   ├── veri.py                   atomik kayıt + yedekleme
│   ├── log.py
│   ├── pdf_export.py             3 PDF türü (Kesim Kartı, Malzeme, Görsel) + QR kod
│   ├── export_manager.py         JSON/CSV/XML dışa aktarma
│   ├── template_manager.py       Proje şablon yönetimi
│   ├── drive_sync.py             Google Drive OAuth2 senkronizasyon
│   ├── i18n/                     Çok dil altyapısı
│   ├── core/
│   │   └── business/
│   │       ├── stats_service.py  ProjeIstatistikleri, fire trendi
│   │       ├── cost_service.py   MaliyetSonucu, kâr marjı
│   │       └── batch_service.py  CSV/Excel toplu içe aktarma, bulk delete
│   ├── reports/                  TXT/Excel/PDF rapor modülleri
│   └── utils/
│       ├── error_handler.py      GlobalExceptionHandler, wrap_slot dekoratörü
│       ├── theme_manager.py      ThemeManager dark/light/sistem
│       └── backup_manager.py     ZIP yedekleme
├── controllers/
│   ├── stok_controller.py        arama/filtre/siralama destekli CRUD
│   ├── parca_controller.py       arama/filtre/siralama destekli CRUD
│   └── optimizasyon_controller.py (+ YedekController)
└── frontend/
    ├── ui_stok.py
    ├── ui_parca.py
    ├── ui_optimizasyon.py
    ├── ui_dashboard.py           4 metrik kart, profil dağılımı grafikleri
    ├── commands.py               QUndoCommand subclass'ları (Stok/Parça Ekle/Sil/Güncelle)
    ├── state/
    │   ├── app_state.py          Qt-bağımsız dataclass uygulama durumu
    │   └── signals.py            Merkezi Qt sinyalleri
    └── widgets/
        ├── search_bar.py         SearchBar — 250ms debounce, profil filtresi
        ├── tables.py             LazyTableModel (MVC QTableView)
        ├── progress_dialog.py    Uzun işlem ilerleme dialogu
        ├── notifications.py      Toast bildirimleri
        ├── buttons.py            Özel buton bileşenleri
        ├── selectors.py          Özel seçici bileşenler
        └── styles.py             Tema stillleri (dark/light)
```

---

## 9️⃣ Oturum Geçmişi

| Tarih | Yapılanlar |
|-------|------------|
| 13.03.2026 | v1.0–v1.2: modüler yapı, algoritmalar, stabilite, yedekleme |
| 14.03.2026 | A4 Algoritma motoru, V1 Görselleştirme |
| 15.03.2026 | V3 Maliyet, V4 Tablo düzenleme, bug fix'ler |
| 16.03.2026 | Qt geçişi, CutOpt Pro teması, UI iyileştirmeleri, QPainter logo |
| 16.03.2026 | Controller mimarisi, hata yönetimi, profil DB 509'a genişletildi |
| 16.03.2026 | normalize_kod, Excel varyasyon tanıma, bölme dialogu, onay UI |
| 17.03.2026 | V7 Çoklu Proje: projeler/ yapısı, migrate, ProjelerDlg, set_aktif_proje |
| 18.03.2026 | Toolbar & Klavye Kısayolları (Ctrl+1-3, S, E, P, F5, Q), Birleşik Kesim Raporu (txt) |
| 19.03.2026 | Faz A: GlobalExceptionHandler (error_handler.py), ThemeManager dark/light (theme_manager.py) |
| 19.03.2026 | Faz B: Undo/Redo (QUndoStack + commands.py), Otomatik Kaydetme (5dk, recovery), Responsive UI |
| 20.03.2026 | Faz B: MVC Tablo (LazyTableModel), SearchBar (250ms debounce), Dashboard & İstatistikler (StatsService) |
| 21.03.2026 | Faz C backend: CostService, BatchService, tüm sinyal entegrasyonları |
| 22.03.2026 | Faz C UI entegrasyonu: ui_dashboard.py, progress_dialog.py, arama/filtre bağlantıları |
| 23.03.2026 | Faz D3: Test Coverage (24 test dosyası, conftest.py, controller+integration testleri) |
| 23.03.2026 | Faz D4: İhracat/İthalat (export_manager.py, template_manager.py, drive_sync.py Google OAuth2) |

---

## 1️⃣1️⃣ v2.3 Çoklu Proje Desteği  ✅ Tamamlandı

| Madde | Durum | Detay |
|-------|-------|-------|
| projeler/ dizin yapısı | ✅ | Her proje kendi klasöründe stok_data.json + stok.xlsx + yedekler/ |
| set_aktif_proje() | ✅ | Module-level aktif proje; tüm veri fonksiyonları otomatik kullanır |
| migrate_legacy_data() | ✅ | Eski tek-proje stok_data.json otomatik taşınır |
| app_config.json | ✅ | Aktif proje oturum arası hatırlanır |
| proje_listesi / yeni_proje / sil_proje / yeniden_adlandir | ✅ | Tam CRUD |
| Sidebar "🗂 Projeler" butonu | ✅ | Proje yönetim dialogunu açar |
| _ProjelerDlg | ✅ | Tablo: ad/stok/parça/durum; Yeni/Aç/Yeniden Adlandır/Sil butonları |
| _init_projeler() / _proje_yukle() | ✅ | App başlangıç ve geçiş mantığı |

---

## 🔟 Bekleyen Maddeler

Tüm v2.0-v2.3 özellikleri tamamlandı! 🎉

---

## 📋 v2.4 Güncellemesi
 
 **Durum:** Faz 1, 2 ve 3 (Backend + UI) tamamlandı. Faz D büyük ölçüde tamamlandı.
 **Hedef:** PDF export, undo/redo, dashboard, UX iyileştirmeleri, Performans Optimizasyonu
 
 Detaylı plan için: [V2_GUNCELLEME_PLANI.md](V2_GUNCELLEME_PLANI.md)
 
 ### Öncelikli Özellikler
 - ⭐⭐⭐ PDF Kesim Kartı Export ✅
 - ⭐⭐⭐ Excel İyileştirmeleri (grafikler, dashboard) ✅
 - ⭐⭐ Undo/Redo Sistemi ✅
 - ⭐⭐ Toolbar & Keyboard Shortcuts ✅
 - ⭐⭐ Dashboard & İstatistikler ✅
 - ⭐⭐ Maliyet Takibi ✅
 - ⭐⭐ Arama ve Batch İşlemler ✅
 - ⭐⭐ Performans (MVC Tablo Entegrasyonu) ✅
 - ⭐⭐ İhracat/İthalat (ExportManager, TemplateManager) ✅
 - ⭐⭐ Test Coverage genişletme (Controller + Integration testler) ✅
 - ⭐ Google Drive Bulut Senkronizasyon Altyapısı ✅
 
 ### Planlanan Fazlar
 - **Faz 1 (2-3 hafta):** PDF Export, Undo/Redo, Toolbar ✅
 - **Faz 2 (1-2 hafta):** Dashboard, Maliyet Takibi, Arama ✅
 - **Faz 3 (1 hafta):** Batch İşlemler, Tema, Responsive ✅
 - **Faz D (Teknik):** D3 Test Coverage ✅ | D4 İhracat/İthalat ✅ | DriveSync ✅ | D2 ProfileCache ✅ | D1 Bildirim Geçmişi ⏳

 **Toplam 20 özellik** planlanmış, 18+'i tamamlanmıştır.
