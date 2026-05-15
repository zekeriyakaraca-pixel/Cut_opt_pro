# CutOpt Pro — V2 Kalan Özellikler: Modüler Mimari Uygulama Planı

> Oluşturulma: 19.03.2026
> **Son Güncelleme: 24.03.2026 - Faz D3 (Test Coverage) + D4 (İhracat/İthalat) Tamamlandı, DriveSync eklendi. D1 (Bildirim Geçmişi) + D2 (ProfileCache) devam ediyor.** ✅
> Durum: Aktif — Faz A+B+C+D3+D4 tamamlandı (15/16 özellik), D1+D2-cache devam ediyor
> Önceki Plan: V2_GUNCELLEME_PLANI.md (16/20 özellik tamamlandı)
> Bu Dosya: Kalan 2 özellik (D1, D2 Cache) ve bonus özellikler

---

## Bağlam

V2_GUNCELLEME_PLANI.md'deki 20 özellikten 4'ü tamamlandı:
✅ PDF Kesim Kartı Export | ✅ Excel İyileştirmeleri | ✅ Birleşik Kesim Raporu | ✅ Toolbar & Shortcuts

Kalan 16 özellik, modüler mimariye (Refactoring Faz 1–5, REFACTORING_PLAN.md) uygun şekilde eklendi.

**Katman Kuralları — Her özellik bu yapıya oturmalı:**

| Katman | Dizin | Kural |
|--------|-------|-------|
| İş mantığı | `backend/core/business/` | Qt içermez, birim test edilebilir |
| Yardımcı araçlar | `backend/utils/` | Qt içermez, birim test edilebilir |
| Qt-free state | `frontend/state/app_state.py` | Dataclass, Qt bağımlılığı yok |
| Qt sinyalleri | `frontend/state/signals.py` | Tüm yeni Signal() buraya eklenir |
| Yeni widget'lar | `frontend/widgets/` | Odaklı, tek sorumluluk |
| Yeni sayfalar | `frontend/ui_*.py` | QWidget tabanlı sayfalar |
| Qt komutları | `frontend/commands.py` | QUndoCommand subclass'ları |
| Testler | `tests/` | Her yeni modülün testi burada |

---

## ✅ Tamamlananlar (V2_GUNCELLEME_PLANI.md'den)

- **PDF Export** — `backend/pdf_export.py` (3 PDF türü + QR kod)
- **Excel İyileştirmeleri** — 6 sayfalı çalışma kitabı + grafikler + maliyet analizi
- **Birleşik Kesim Raporu** — profil başına tek `.txt` dosyası
- **Toolbar & Kısayollar** — 8 klavye kısayolu (Ctrl+1-3, S, E, P, F5, Q)

---

## Faz A — Temel Altyapı (Paralel Yapılabilir)

### A1 — Hata Yönetimi ⭐⭐
**Durum:** ✅ Tamamlandı (19.03.2026)

**Yeni dosyalar:**
- `backend/utils/error_handler.py`
- `tests/test_error_handler.py`

**Değiştirilen:** `main.py`, `backend/log.py`

```python
class GlobalExceptionHandler:
    @classmethod
    def install(cls, parent_widget): ...    # sys.excepthook'u değiştirir
    @staticmethod
    def handle_exception(exc_type, exc_value, exc_tb): ...
    @staticmethod
    def user_friendly_dialog(parent, exc): ...  # katlanabilir QDialog

def wrap_slot(fn):
    """Qt slot'larını try/except ile saran dekoratör."""
```

**Yeni sinyal:** `uygulama_hatasi = Signal(str)`

**Entegrasyon:** `main.py.__init__()` içinde `GlobalExceptionHandler.install(self)` çağrısı.

---

### A2 — Dark/Light Tema Yöneticisi ⭐
**Durum:** ✅ Tamamlandı (19.03.2026)

**Yeni dosyalar:**
- `backend/utils/theme_manager.py`
- `tests/test_theme_manager.py`

**Değiştirilen:** `backend/config.py`, `app_config.json`, `frontend/widgets/styles.py`, `main.py`

```python
class ThemeManager:             # Qt-free
    def get_active_theme(self) -> str       # "dark" | "light"
    def set_theme(self, name: str)          # config'e yazar
    def get_colors(self) -> dict            # RENKLER veya LIGHT_RENKLER
    def detect_system_theme(self) -> str   # winreg okur (Windows)
```

`frontend/widgets/styles.py` değişikliği: Mevcut `APP_STYLE` ve `TABLE_STYLE` sabitlerini
**koruyarak** (geriye uyumluluk) `get_app_style(colors: dict) -> str` ve
`get_table_style(colors: dict) -> str` fabrika fonksiyonları eklenir.

`backend/config.py` değişikliği: Mevcut `RENKLER` dict yanına `LIGHT_RENKLER` dict ekle.

**Yeni sinyal:** `tema_degisti = Signal(str)  # "dark" | "light"`
**Yeni AppState alanı:** `tema: str = "dark"`

---

## Faz B — Kritik Özellikler (A tamamlandıktan sonra)

### B1 — Undo/Redo Sistemi ⭐⭐
**Durum:** ✅ Tamamlandı (19.03.2026)

**Yeni dosyalar:**
- `backend/core/business/command_service.py`  — Qt-free CommandRecord dataclass
- `frontend/commands.py`  — QUndoCommand subclass'ları (Qt içerir)
- `tests/test_command_service.py`

**Değiştirilen:** `main.py`, `controllers/stok_controller.py`, `controllers/parca_controller.py`

```python
# backend/core/business/command_service.py  (Qt-free)
@dataclass
class CommandRecord:
    operation: str          # "stok_ekle" | "stok_sil" | "stok_guncelle" | ...
    before: Any             # snapshot (deep copy — sadece etkilenen kayıtlar)
    after: Any
    timestamp: datetime = field(default_factory=datetime.now)
    description: str = ""

# frontend/commands.py  (Qt içerir — QUndoCommand subclass'ları)
class StokEkleCommand(QUndoCommand): ...
class StokSilCommand(QUndoCommand): ...
class StokGuncelleCommand(QUndoCommand): ...
class ParcaEkleCommand(QUndoCommand): ...
class ParcaSilCommand(QUndoCommand): ...
class ParcaGuncelleCommand(QUndoCommand): ...
```

**Controller değişikliği (geriye uyumlu):**
```python
def stok_ekle(self, kayit: dict, undo_stack=None) -> bool:
    if undo_stack:
        undo_stack.push(StokEkleCommand(self._data, kayit, get_signals()))
    else:
        self._data["stok"].append(kayit)  # eski davranış
```

**main.py eklemeleri:**
```python
self._undo_stack = QUndoStack(self)
# _kisayollari_kur() içine:
("Ctrl+Z", self._undo_stack.undo),
("Ctrl+Y", self._undo_stack.redo),
```

**Yeni sinyaller:** `undo_stack_degisti = Signal(bool, bool)  # can_undo, can_redo`

---

### B2 — Otomatik Kaydetme & Recovery ⭐
**Durum:** ✅ Tamamlandı (19.03.2026)

**Yeni dosyalar:**
- `backend/utils/autosave_manager.py`  — Qt-free
- `tests/test_autosave_manager.py`

**Değiştirilen:** `main.py`, `frontend/state/app_state.py`, `frontend/state/signals.py`

```python
class AutosaveManager:           # Qt-free
    def __init__(self, proje_dir: str, interval_sec: int = 300): ...
    def save_recovery(self, data: dict) -> str      # recovery dosya yolunu döner
    def load_recovery(self) -> Optional[dict]       # yoksa None
    def clear_recovery(self): ...                   # başarılı kayıt sonrası sil
    def has_recovery(self) -> bool
```

**main.py entegrasyonu:**
- `QTimer` (her 5 dk): `state.is_dirty` True ise `autosave_manager.save_recovery()` çağrılır
- Açılışta `has_recovery()` True → `QMessageBox` "Kurtarılabilir veri bulundu, geri yüklensin mi?"
- Status bar label: `dirty_degisti` sinyaline göre "Kaydedilmedi ●" (turuncu) / "Kaydedildi ✓" (yeşil)

**Yeni AppState alanları:**
```python
is_dirty: bool = False
otomatik_kayit_aralik: int = 300    # saniye, config'den yüklenir

def mark_dirty(self) -> None: self.is_dirty = True
def clear_dirty(self) -> None: self.is_dirty = False
```

**Yeni sinyaller:**
```python
dirty_degisti       = Signal(bool)
otomatik_kaydedildi = Signal(str)   # recovery dosya yolu
kurtarma_mevcut     = Signal(str)   # başlangıçta recovery bulunursa
```

---

## Faz C — Orta Öncelik Özellikler

### C1 — Gelişmiş Arama & Filtreleme ⭐⭐
**Durum:** ✅ Tamamen Tamamlandı (20.03.2026)

**Yeni dosyalar:**
- `frontend/widgets/search_bar.py`
- `tests/test_search_bar.py`

**Değiştirilen:** `frontend/ui_stok.py`, `frontend/ui_parca.py`, `controllers/stok_controller.py`, `controllers/parca_controller.py`

```python
class SearchBar(QWidget):
    arama_degisti = Signal(str, dict)   # metin, filtreler

    def get_text(self) -> str: ...
    def get_filters(self) -> dict: ...
    def clear(self): ...
```

Bileşenler: `QLineEdit` (büyüteç icon placeholder) + `QComboBox` (profil tipi filtresi) + sıralama yön butonu.
250ms debounce: `QTimer.singleShot(250, ...)`.

**Controller uzantısı (geriye uyumlu):**
```python
def stok_listesi_al(self,
                    profil_filtre: str = "Tümü",
                    arama: str = "",           # YENİ — varsayılan boş
                    siralama: str = "cinsi",   # YENİ
                    siralama_yon: str = "asc"  # YENİ
                    ) -> list[tuple[int, dict]]:
```

**Yeni AppState alanları:**
```python
stok_arama: str = ""
parca_arama: str = ""
stok_filtre: Dict[str, Any] = field(default_factory=dict)
parca_filtre: Dict[str, Any] = field(default_factory=dict)
```

---

### C2 — Dashboard & İstatistikler ⭐⭐
**Durum:** ✅ Tamamen Tamamlandı (20.03.2026)

**Yeni dosyalar:**
- `backend/core/business/stats_service.py`  — Qt-free
- `frontend/ui_dashboard.py`  — 4. sayfa
- `tests/test_stats_service.py`

**Değiştirilen:** `main.py` (4. sidebar butonu + Ctrl+4 kısayolu)

```python
class StatsService:              # Qt-free, birim test edilebilir
    def hesapla(self, data: dict, son_sonuclar: dict) -> dict:
        """
        Returns:
            toplam_stok_cubuk: int
            toplam_parca: int
            toplam_parca_adet: int
            ortalama_verimlilik: float   # 0-1
            toplam_fire_mm: int
            profil_dagilimi: dict        # {"IPE200": 15, ...} top 10
            maliyet_toplam: float
            fire_orani: float            # 0-1
        """
```

`frontend/ui_dashboard.py` (QWidget sayfa):
- 4 metrik kartı (QFrame tile'lar): stok çubuk sayısı, parça sayısı, ort. verimlilik, toplam maliyet
- `PySide6.QtCharts`: `QBarSeries` (top 10 profil dağılımı) + `QPieSeries` (fire vs kullanılan)
- `stok_degisti`, `parca_degisti`, `optimizasyon_tamamlandi` sinyallerine bağlı otomatik yenileme
- Yenile butonu

`main.py` sidebar eklemesi:
```python
("📊  Dashboard", "dashboard"),   # 4. buton
("Ctrl+4", lambda: self.show_page("dashboard")),
```

**Yeni sinyaller:** `istatistik_guncellendi = Signal(dict)`
**Yeni AppState alanları:** `cached_stats: Dict[str, Any] = field(default_factory=dict)`

---

### C3 — Maliyet Takibi ⭐⭐
**Durum:** ✅ Tamamen Tamamlandı (20.03.2026)

**Yeni dosyalar:**
- `backend/core/business/cost_service.py`  — Qt-free
- `tests/test_cost_service.py`

**Değiştirilen:** `frontend/ui_stok.py` (Maliyet sütunu ekle), `frontend/ui_dashboard.py` (C2 bağımlılığı)

```python
@dataclass
class MaliyetSonucu:
    profil: str
    kg_m: float           # profil_database.json'dan
    fiyat_m: float        # stok.fiyat_m
    toplam_m: float       # stok_boyu * adet / 1000
    toplam_kg: float      # toplam_m * kg_m
    toplam_maliyet: float # toplam_m * fiyat_m
    fire_m: float         # fire mm / 1000
    fire_maliyet: float   # fire_m * fiyat_m

class CostService:          # Qt-free
    def hesapla_stok_maliyet(self, stok: list, profil_db: list) -> list[MaliyetSonucu]
    def hesapla_fire_maliyet(self, stok: list, sonuclar: dict, profil_db: list) -> float
    def kar_marji_hesapla(self, maliyet: float, satis_fiyat: float) -> float
        # Returns: (satis - maliyet) / satis * 100
```

`profil_database.json`'dan `kg_m` cross-reference. `stok.fiyat_m` alanı zaten mevcut.

**Yeni sinyaller:** `maliyet_guncellendi = Signal(dict)`

---

### C4 — Batch İşlemler ⭐ (B1 Undo bağımlılığı)
**Durum:** ✅ Tamamen Tamamlandı (20.03.2026)

**Yeni dosyalar:**
- `backend/core/business/batch_service.py`  — Qt-free
- `frontend/widgets/progress_dialog.py`
- `tests/test_batch_service.py`

**Değiştirilen:** `controllers/stok_controller.py`, `controllers/parca_controller.py`, `frontend/ui_stok.py`, `frontend/ui_parca.py`, `frontend/commands.py` (BatchSilCommand ekle)

```python
class BatchService:             # Qt-free
    def csv_oku(self, yol: str) -> tuple[list[dict], list[str]]
        # Returns: (satırlar, hatalar)
    def excel_oku(self, yol: str) -> tuple[list[dict], list[str]]
    def validate_batch(self, rows: list, tip: str) -> tuple[list[dict], list[str]]
    def bulk_delete_indices(self, data_list: list, indices: list[int]) -> list
        # Returns: silinen kayıtlar (undo için B1 BatchSilCommand'e verilir)

class ProgressDialog(QDialog):
    iptal_istendi = Signal()
    def set_progress(self, current: int, message: str = ""): ...
    def finish(self, summary: str): ...
```

>5000 satır dosyalar için `BatchWorker(QThread)` (ProgressDialog içinde) → UI thread kilitlenmez.

**Yeni sinyaller:**
```python
toplu_islem_ilerleme   = Signal(int, int, str)   # current, total, mesaj
toplu_islem_tamamlandi = Signal(int, list)        # imported_count, errors
```

---

## Faz D — Teknik Kalite & Cila

**Toplam Tahmini Süre:** 15-20 saat
**Önerilen Uygulama Sırası:** D2 → D3 → D1 → D4
(Önce performans ve testler, sonra kullanıcı deneyimi iyileştirmeleri)

### D1 — Bildirim Sistemi İyileştirme ⭐
**Durum:** ⏳ Planlandı (Eksik: `notification_history.py` henüz oluşturulmadı)
**Tahmini Süre:** 2-3 saat
**Öncelik:** Orta (kullanıcı deneyimi)

**Yeni dosyalar:**
- `frontend/widgets/notification_history.py`
- `tests/test_notification_history.py`

**Değiştirilen:** `frontend/widgets/notifications.py`, `main.py`

```python
class NotificationHistoryPanel(QWidget):
    """Sağ kenar drawer veya alt panel."""
    def add_notification(self, mesaj: str, tur: str, zaman: datetime): ...
    def clear_history(self): ...
```

Uzun mesajlar (>80 karakter) için "Detay ▼" butonu → `QDialog` ile tam metin.
`main.py`'de `signals.bildirim` → hem `toast()` hem `history_panel.add_notification()`.

**Yeni AppState alanları:**
```python
bildirim_gecmisi: List[Dict[str, Any]] = field(default_factory=list)
bildirim_gecmis_max: int = 100   # kayan pencere
```
**Yeni sinyaller:** `bildirim_gecmisi_degisti = Signal()`

---

### D2 — Performans Optimizasyonu ⭐⭐
**Durum:** 🔄 Kısmen Tamamlandı (UI `QTableView` LazyTableModel entegrasyonu TAMAM, `profile_cache.py` modülü EKSIK)
**Tahmini Süre:** 1-2 saat (yalnızca ProfileCache backend modülü kaldı)
**Öncelik:** Yüksek (büyük veri setleri için kritik)

**Yeni dosyalar:**
- `backend/utils/profile_cache.py`  — Singleton, Qt-free
- `tests/test_profile_cache.py`

**Değiştirilen:** `backend/config.py`, `frontend/widgets/tables.py`

```python
class ProfileCache:             # Singleton, Qt-free
    _instance = None

    @classmethod
    def get(cls) -> 'ProfileCache': ...

    def load(self, db_path: str) -> None
        # profil_database.json yükler, kod→profil index oluşturur
    def find(self, kod: str) -> Optional[dict]   # O(1) lookup
    def by_tip(self, tip: str) -> list[dict]
    def all_codes(self) -> list[str]
    def invalidate(self) -> None
```

`frontend/widgets/tables.py` eklemesi:
```python
class LazyTableModel(QAbstractTableModel):
    """Büyük tablolar için sayfalı veri modeli (100 satır/sayfa)."""
    ...

def qt_lazy_table(parent=None, headers=None, row_count=0, data_provider=None) -> QTableView:
    """Büyük veri setleri için lazy-loaded tablo."""
```

Geriye uyumluluk: `qt_table()` değişmez, tüm mevcut çağrılar çalışmaya devam eder.

---

### D3 — Test Coverage Genişletme ⭐
**Durum:** ✅ Tamamlandı (23.03.2026) — Hedef: %80+
**Tamamlananlar:**
- `tests/conftest.py` ✅
- `tests/test_stok_controller.py` ✅
- `tests/test_parca_controller.py` ✅
- `tests/test_optimizasyon_controller.py` ✅
- `tests/test_integration_proje.py` ✅
**Tahmini Süre:** 6-8 saat
**Öncelik:** Yüksek (kod kalitesi ve sürdürülebilirlik)

**Yeni dosyalar:**
- `tests/conftest.py`
- `tests/test_stok_controller.py`
- `tests/test_parca_controller.py`
- `tests/test_optimizasyon_controller.py`
- `tests/test_integration_proje.py`

```python
# tests/conftest.py
@pytest.fixture(scope="session")
def qt_app():
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app

@pytest.fixture
def temp_proje_dir(tmp_path):
    """Boş stok_data.json içeren geçici proje dizini."""
    (tmp_path / "stok_data.json").write_text('{"stok":[],"parcalar":[],"proje":{}}')
    return str(tmp_path)
```

- Controller testleri: `self._data` dict mock edilir — dosya I/O gerekmez
- Integration testleri: `DataRepository` üzerinden tam save/load döngüsü
- UI testleri (pytest-qt): button click, dialog, shortcut testleri

---

### D4 — İhracat/İthalat Genişletme ⭐
**Durum:** ✅ Büyük Ölçüde Tamamlandı (23.03.2026) — Bonus: TemplateManager + DriveSync da eklendi
**Tamamlananlar:**
- `backend/core/business/export_service.py` ✅ — JSON, CSV, XML export
- `backend/template_manager.py` ✅ — Proje şablon yönetimi
- `backend/drive_sync.py` ✅ — Google Drive OAuth2 bulut senkronizasyon altyapısı (credentials.json gerektirir)

**Yeni dosyalar:**
- `backend/core/business/export_service.py`  — Qt-free
- `tests/test_export_service.py`
- `backend/template_manager.py`
- `backend/drive_sync.py`

**Değiştirilen:** `frontend/ui_optimizasyon.py` (format menüsü), `main.py` (Ctrl+Shift+E)

```python
class ExportService:            # Qt-free
    def export_csv(self, data: dict, yol: str, what: str = "stok") -> int
        # Returns: yazılan satır sayısı
    def export_json(self, data: dict, yol: str) -> None
        # Pretty-print, tüm proje verisi
    def export_xml(self, data: dict, yol: str) -> None
        # xml.etree.ElementTree kullanır — ek bağımlılık yok
    def proje_sablonu_olustur(self, data: dict, yol: str) -> None
        # stok/parça boşaltılmış proje şablonu
    def import_csv(self, yol: str, what: str = "stok") -> tuple[list, list]
        # Returns: (rows, errors)
```

**Yeni sinyaller:** `ihracat_tamamlandi = Signal(str, str)  # format, dosya_yolu`

---

## Toplu Değişiklik Özeti

### Tüm Yeni AppSignals (`frontend/state/signals.py`)

```python
# A1 — Hata Yönetimi
uygulama_hatasi        = Signal(str)           # traceback string

# A2 — Tema
tema_degisti           = Signal(str)           # "dark" | "light"

# B1 — Undo/Redo
undo_stack_degisti     = Signal(bool, bool)    # can_undo, can_redo

# B2 — Otomatik Kaydetme
dirty_degisti          = Signal(bool)          # True = kaydedilmemiş değişiklik
otomatik_kaydedildi    = Signal(str)           # recovery dosya yolu
kurtarma_mevcut        = Signal(str)           # başlangıçta recovery bulunursa

# C2 — Dashboard
istatistik_guncellendi = Signal(dict)

# C3 — Maliyet
maliyet_guncellendi    = Signal(dict)

# C4 — Batch
toplu_islem_ilerleme   = Signal(int, int, str) # current, total, mesaj
toplu_islem_tamamlandi = Signal(int, list)     # count, errors

# D1 — Bildirim Geçmişi
bildirim_gecmisi_degisti = Signal()

# D4 — İhracat
ihracat_tamamlandi     = Signal(str, str)      # format, dosya_yolu
```

### Tüm Yeni AppState Alanları (`frontend/state/app_state.py`)

```python
# A2 — Tema
tema: str = "dark"

# B2 — Dirty tracking
is_dirty: bool = False
otomatik_kayit_aralik: int = 300    # saniye

def mark_dirty(self) -> None: self.is_dirty = True
def clear_dirty(self) -> None: self.is_dirty = False

# C1 — Arama state
stok_arama: str = ""
parca_arama: str = ""
stok_filtre: Dict[str, Any] = field(default_factory=dict)
parca_filtre: Dict[str, Any] = field(default_factory=dict)

# C2 — Dashboard
cached_stats: Dict[str, Any] = field(default_factory=dict)

# D1 — Bildirim geçmişi
bildirim_gecmisi: List[Dict[str, Any]] = field(default_factory=list)
bildirim_gecmis_max: int = 100
```

---

## Dosya Manifestosu

### Yeni Dosyalar (32 adet)

| Dosya | Faz | Katman |
|-------|-----|--------|
| `backend/utils/error_handler.py` | A1 | utils |
| `backend/utils/theme_manager.py` | A2 | utils |
| `backend/utils/autosave_manager.py` | B2 | utils |
| `backend/utils/profile_cache.py` | D2 | utils |
| `backend/core/business/command_service.py` | B1 | business |
| `backend/core/business/stats_service.py` | C2 | business |
| `backend/core/business/cost_service.py` | C3 | business |
| `backend/core/business/batch_service.py` | C4 | business |
| `backend/core/business/export_service.py` | D4 | business |
| `backend/template_manager.py` | D4 | backend (bonus) |
| `backend/drive_sync.py` | D4 | backend (bonus) |
| `frontend/commands.py` | B1 | frontend |
| `frontend/ui_dashboard.py` | C2 | frontend |
| `frontend/widgets/search_bar.py` | C1 | widgets |
| `frontend/widgets/progress_dialog.py` | C4 | widgets |
| `frontend/widgets/notification_history.py` | D1 | widgets |
| `tests/conftest.py` | D3 | tests |
| `tests/test_error_handler.py` | A1 | tests |
| `tests/test_theme_manager.py` | A2 | tests |
| `tests/test_autosave_manager.py` | B2 | tests |
| `tests/test_command_service.py` | B1 | tests |
| `tests/test_search_bar.py` | C1 | tests |
| `tests/test_stats_service.py` | C2 | tests |
| `tests/test_cost_service.py` | C3 | tests |
| `tests/test_batch_service.py` | C4 | tests |
| `tests/test_notification_history.py` | D1 | tests |
| `tests/test_profile_cache.py` | D2 | tests |
| `tests/test_stok_controller.py` | D3 | tests |
| `tests/test_parca_controller.py` | D3 | tests |
| `tests/test_optimizasyon_controller.py` | D3 | tests |
| `tests/test_integration_proje.py` | D3 | tests |
| `tests/test_export_service.py` | D4 | tests |

### Değiştirilen Mevcut Dosyalar (14 adet)

| Dosya | Faz(lar) | Değişiklik Türü |
|-------|---------|----------------|
| `frontend/state/signals.py` | A1, A2, B1, B2, C1–C4, D1, D4 | 12 yeni Signal() ekle |
| `frontend/state/app_state.py` | A2, B2, C1, C2, D1 | 10 yeni alan + 2 metod |
| `frontend/widgets/styles.py` | A2 | Factory fonksiyonlar ekle, sabitler korun |
| `frontend/widgets/notifications.py` | D1 | Detay butonu + click signal |
| `frontend/widgets/tables.py` | D2 | LazyTableModel + qt_lazy_table() |
| `frontend/commands.py` | C4 | BatchSilCommand ekle |
| `frontend/ui_stok.py` | C1, C3, C4 | SearchBar + maliyet sütunu + bulk import |
| `frontend/ui_parca.py` | C1, C4 | SearchBar + bulk import |
| `frontend/ui_optimizasyon.py` | D4 | format menüsü ekle |
| `backend/config.py` | A2, D2 | LIGHT_RENKLER ekle, ProfileCache entegrasyon |
| `backend/log.py` | A1 | StructuredFormatter + RotatingFileHandler |
| `controllers/stok_controller.py` | B1, C1, C4 | undo_stack param + filtre + bulk ops |
| `controllers/parca_controller.py` | B1, C1, C4 | Aynı pattern |
| `main.py` | A1, A2, B1, B2, C2, D1, D4 | Handler kurulum + QTimer + QUndoStack + Dashboard + Ctrl+Shift+E |
| `app_config.json` | A2, B2 | "tema" + "otomatik_kayit_aralik" key'leri |

---

## Uygulama Sırası (Bağımlılık Analizi)

```
Faz A (paralel)
  ├── A1: Hata Yönetimi          → backend/utils/error_handler.py
  └── A2: Tema Yöneticisi        → backend/utils/theme_manager.py

Faz B (A bitince)
  ├── B1: Undo/Redo              → command_service.py + frontend/commands.py
  └── B2: Otomatik Kaydetme      → autosave_manager.py

Faz C (B2 bitmeli; C4 için B1 de bitmeli)
  ├── C1: Gelişmiş Arama         → search_bar.py + controller uzantıları
  ├── C2: Dashboard              → stats_service.py + ui_dashboard.py
  ├── C3: Maliyet Takibi         → cost_service.py
  └── C4: Batch İşlemler         → batch_service.py + progress_dialog.py [B1 gerekir]

Faz D (C tamamlandıktan sonra)
  ├── D1: Bildirim Geçmişi       → notification_history.py
  ├── D2: Performans             → profile_cache.py + LazyTableModel
  ├── D3: Test Coverage          → conftest.py + controller testleri
  └── D4: İhracat/İthalat        → export_service.py
```

---

## Doğrulama Stratejisi

**Her faz sonunda:**
```bash
pytest tests/ -v                            # tüm testler geçmeli
pytest tests/test_<yeni_modül>.py -v        # yeni modül testleri
```

**Geriye uyumluluk kontrolleri:**
```python
# Bu importlar her zaman çalışmalı:
from frontend.widgets import qt_btn, APP_STYLE, qt_table
from frontend.state import AppState, AppSignals, get_signals
from backend.core.business import ProjectService, StockService
```

**Test sayısı hedefi:**
- Mevcut: 131 test
- Faz A-D sonrası: 200+ test
- Coverage hedefi: %80+

---

## Versiyon Hedefleri

| Versiyon | Kapsam | Durum |
|----------|--------|-------|
| v2.4.0 | Faz 1 tamamlandı (PDF/Excel/Toolbar) | ✅ Tamamlandı |
| v2.4.1 | Faz A + B (Hata yönetimi, Tema, Undo, Autosave) | ✅ Tamamlandı |
| v2.4.2 | Faz C (Dashboard, Arama, Maliyet, Batch) | ✅ Tamamlandı (UI Dahil) |
| v2.5.0 | Faz D (Test coverage %80+, Performans) | 🔄 Devam Ediyor (MVC Tablo Tamam) |

---

## Faz 5 (Opsiyonel — Sonraya Bırak)

Bunlar büyük bağımlılık gerektiren, düşük öncelikli özellikler:
- **Çoklu Dil Desteği** — QTranslator + i18n altyapısı (5 gün)
- **Bulut Senkronizasyonu** — Google Drive API / Dropbox (7 gün)
- **Mobil Export** — QR kod + HTTP server + responsive HTML (3 gün)

---

---

## 🚀 Faz D Hızlı Başlangıç Kılavuzu

### Adım 1: D2 — Performans Optimizasyonu (4-5 saat)
```bash
# 1. ProfileCache singleton oluştur
touch backend/utils/profile_cache.py
touch tests/test_profile_cache.py

# 2. LazyTableModel ekle
# frontend/widgets/tables.py güncellenecek

# 3. Testleri çalıştır
pytest tests/test_profile_cache.py -v
```

### Adım 2: D3 — Test Coverage (%80+ hedef, 6-8 saat)
```bash
# 1. conftest.py fixtures oluştur
touch tests/conftest.py

# 2. Controller testleri ekle
touch tests/test_stok_controller.py
touch tests/test_parca_controller.py
touch tests/test_optimizasyon_controller.py

# 3. Integration test ekle
touch tests/test_integration_proje.py

# 4. Coverage raporu
pytest --cov=backend --cov=frontend --cov-report=html
```

### Adım 3: D1 — Bildirim Geçmişi (2-3 saat)
```bash
# 1. NotificationHistoryPanel widget oluştur
touch frontend/widgets/notification_history.py
touch tests/test_notification_history.py

# 2. main.py'ye entegre et
# 3. Signal bağlantılarını kur
```

### Adım 4: D4 — İhracat/İthalat (3-4 saat)
```bash
# 1. ExportService oluştur
touch backend/core/business/export_service.py
touch tests/test_export_service.py
touch backend/template_manager.py
touch backend/drive_sync.py

# 2. ui_optimizasyon.py format menüsü ekle
# 3. Ctrl+Shift+E kısayolu ekle
```

---

## İlerleme Özeti

### ✅ Tamamlanan Özellikler (15/16)
**Faz A — Temel Altyapı:**
- A1: Hata Yönetimi (error_handler.py)
- A2: Dark/Light Tema (theme_manager.py)

**Faz B — Kritik Özellikler:**
- B1: Undo/Redo Sistemi (command_service.py, commands.py)
- B2: Otomatik Kaydetme & Recovery (autosave_manager.py)

**Faz C — Orta Öncelik:**
- C1: Gelişmiş Arama & Filtreleme (search_bar.py)
- C2: Dashboard & İstatistikler (stats_service.py, ui_dashboard.py)
- C3: Maliyet Takibi (cost_service.py)
- C4: Batch İşlemler (batch_service.py, progress_dialog.py)

**Faz D — Teknik Kalite & Cila:**
- D3: Test Coverage Genişletme ✅ (conftest, controller testler, integration testler)
- D4: İhracat/İthalat ✅ (ExportManager, TemplateManager, DriveSync)

### ⏳ Kalan Özellikler (1/16)
**Faz D — Hala Eksik:**
- D1: Bildirim Sistemi İyileştirme (`notification_history.py` oluşturulmadı)
- D2: Performans — ProfileCache modülü (`profile_cache.py` oluşturulmadı)

### 📊 Dosya İstatistikleri
- **Yeni oluşturulan:** 21/29 dosya
- **Güncellenmiş:** 14/14 dosya
- **Test sayısı:** 17/30 test dosyası
- **Geriye uyumluluk:** %100 korundu

---

> **Son Güncelleme:** 24.03.2026
> **Durum:** Faz A+B+C+D3+D4 tamamen tamamlandı ✅ (15/16 özellik). D1 (Bildirim Geçmişi) ve D2 (ProfileCache) eksik.
> **Bir sonraki adım:** D2 `profile_cache.py` modülü + D1 `notification_history.py` widgetı eklemek.
