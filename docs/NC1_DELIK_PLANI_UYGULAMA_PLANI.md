# CutOpt Pro v3.0 — NC1/DSTV Dosya Desteği & Delik Planı Modülü

## Gerçek NC1 Dosya Analizi (E-378.nc1)

Verdiğiniz dosyayı satır satır analiz ettim:

```
Satır  1: ST                    ← Dosya başlangıcı (sabit)
Satır  2: ** 378.nc1            ← Dosya adı (bilgi amaçlı)
Satır  3:   DPC84N              ← Proje/Sipariş kodu
Satır  4:   378                 ← POZ NO ★
Satır  5:   301                 ← Çizim/Sıra numarası
Satır  6:   378                 ← İkincil referans
Satır  7:   S275JR              ← KALİTE ★
Satır  8:   2                   ← ADET ★
Satır  9:   IPE120              ← PROFİL CİNSİ ★
Satır 10:   I                   ← DSTV profil tipi kodu
Satır 11:      760.01           ← UZUNLUK (mm) ★
Satır 12:      120.00           ← Profil yüksekliği
Satır 13:       64.00           ← Flanş genişliği
Satır 14:        6.30           ← Flanş kalınlığı
Satır 15:        4.40           ← Gövde (web) kalınlığı
Satır 16:        7.00           ← Köşe yarıçapı
Satır 17:      10.400           ← kg/m ağırlık
Satır 18:       0.475           ← Yüzey alanı (m²/m)
Satır 19-22:   0.000            ← Ek profil parametreleri
Satır 23-26:   (boş satırlar)
Satır 27: AK                   ← Dış kontur bloğu (v = ön yüzey)
Satır 33: AK                   ← Dış kontur bloğu (o = üst flanş)
Satır 39: AK                   ← Dış kontur bloğu (u = alt flanş)
Satır 45: BO                   ← DELİK BLOĞU BAŞLANGICI ★
Satır 46:   v  25.00o  60.00  14.00   ← Yüzey=v, X=25mm, Y=60mm, Çap=14mm
Satır 47:   v  80.00o  60.00  14.00   ← Yüzey=v, X=80mm, Y=60mm, Çap=14mm
Satır 48:   v 680.01o  60.00  14.00   ← Yüzey=v, X=680mm, Y=60mm, Çap=14mm
Satır 49:   v 735.01o  60.00  14.00   ← Yüzey=v, X=735mm, Y=60mm, Çap=14mm
Satır 50: EN                   ← Blok sonu
```

### Çıkarılan Veriler

| Alan | Satır | Ham Değer | Parse Edilen |
|------|-------|-----------|-------------|
| **Poz No** | 4 | `378` | `"378"` |
| **Kalite** | 7 | `S275JR` | `"S275JR"` |
| **Adet** | 8 | `2` | `2` |
| **Profil** | 9 | `IPE120` | `"IPE120"` |
| **Uzunluk** | 11 | `760.01` | `760` (mm, int) |
| **Delik 1** | 46 | `v 25.00o 60.00 14.00` | `{yuzey:"v", x:25, y:60, cap:14}` |
| **Delik 2** | 47 | `v 80.00o 60.00 14.00` | `{yuzey:"v", x:80, y:60, cap:14}` |
| **Delik 3** | 48 | `v 680.01o 60.00 14.00` | `{yuzey:"v", x:680, y:60, cap:14}` |
| **Delik 4** | 49 | `v 735.01o 60.00 14.00` | `{yuzey:"v", x:735, y:60, cap:14}` |

> [!NOTE]
> **Büyük avantaj:** Dosyada profil adı doğrudan `IPE120` olarak geliyor — profil eşleştirme sorunumuz yok! Programımızın profil veritabanıyla doğrudan eşleşecek.

---

## Mevcut Mimari Uyumluluk

```mermaid
graph LR
    NC1[".nc1 dosyaları"] -->|YENİ: nc1_parser.py| PC["ParcaController"]
    XLSX[".xlsx dosyaları"] -->|MEVCUT: excel_io.py| PC
    PC -->|parcalar listesine ekle| VERİ["stok_data.json"]
    VERİ --> OPT["Optimizasyon Motoru"]
    VERİ --> DELİK["YENİ: Delik Planı"]
    
    style NC1 fill:#f97316,color:#fff
    style DELİK fill:#f97316,color:#fff
```

### Etki Analizi

| Bileşen | Değişiklik | Risk |
|---------|-----------|------|
| `backend/algoritma.py` | ❌ Değişmez | Yok |
| `backend/excel_io.py` | ❌ Değişmez | Yok |
| `backend/veri.py` | ❌ Değişmez (JSON opsiyonel alanları otomatik okur) | Yok |
| `backend/pdf_export.py` | ❌ Değişmez | Yok |
| `frontend/ui_optimizasyon.py` | ❌ Değişmez | Yok |
| `controllers/parca_controller.py` | ✏️ `nc1_yukle()` metodu eklenir | Düşük |
| `frontend/ui_parca.py` | ✏️ "NC1 İçe Aktar" butonu eklenir | Düşük |
| `backend/core/data/models.py` | ✏️ `ParcaItem`'a opsiyonel `delikler` eklenir | Düşük |
| `main.py` | ✏️ Sidebar'a "Delik Planı" butonu eklenir | Düşük |

> [!IMPORTANT]
> **Mevcut programın çalışmasını bozacak hiçbir durum yoktur.** Tüm yeni kodlar opsiyonel modüller olarak eklenecek, mevcut akışlar aynen devam edecektir.

---

## Proposed Changes

### Faz 1 — NC1 Parser (Backend)

#### [NEW] [nc1_parser.py](file:///c:/Users/elekc/OneDrive/Masaüstü/programlar/programlar/GUNCELLEME/kesim_qt_build/backend/nc1_parser.py)

Gerçek dosya yapısına göre tasarlanmış parser:

```python
def parse_nc1(filepath: str) -> dict:
    """
    Tek bir NC1 dosyasını parse eder.
    
    Okuma stratejisi (E-378.nc1 referans):
      - Satır 1: "ST" → dosya başlangıcı doğrulaması
      - Satır 4: Poz No
      - Satır 7: Kalite (S275JR, S235JR, S355JR, vb.)
      - Satır 8: Adet (tam sayı)
      - Satır 9: Profil adı (IPE120, HEA200, vb.)
      - Satır 11: Uzunluk (mm, float → int)
      - "BO" bloğu: Delik bilgileri
      - "AK" bloğu: Kontur bilgileri (kaydet ama şimdilik kullanma)
    
    Returns:
        {
            "poz": "378",
            "cinsi": "IPE120",
            "uzunluk": 760,
            "adet": 2,
            "kalite": "S275JR",
            "aciklama": "NC1: 378.nc1",
            "delikler": [
                {"yuzey": "v", "x": 25.0, "y": 60.0, "cap": 14.0},
                ...
            ],
            "profil_detay": {
                "tip": "I", "yukseklik": 120.0,
                "flans_genislik": 64.0, ...
            }
        }
    """

def parse_nc1_folder(folder_path: str) -> list[dict]:
    """Bir klasördeki tüm .nc1 dosyalarını toplu parse eder."""

def parse_nc1_files(file_list: list[str]) -> list[dict]:
    """Verilen dosya yollarının listesini parse eder."""
```

**BO (delik) satırı parse mantığı:**
```
"  v      25.00o     60.00      14.00"
   ↑      ↑          ↑          ↑
   yüzey  X konum    Y konum    Çap (mm)
   
Not: "25.00o" → "o" harfi bulunma işaretidir, sayısal değer "25.00"
```

---

### Faz 2 — Veri Modeli & İçe Aktarım Entegrasyonu

#### [MODIFY] [models.py](file:///c:/Users/elekc/OneDrive/Masaüstü/programlar/programlar/GUNCELLEME/kesim_qt_build/backend/core/data/models.py)

```python
# YENİ dataclass ekle:
@dataclass
class DelikItem:
    yuzey: str     # "v", "h", "o", "u"
    x: float       # X koordinatı (mm)
    y: float       # Y koordinatı (mm)
    cap: float     # Delik çapı (mm)

# ParcaItem'a opsiyonel alan ekle:
@dataclass
class ParcaItem:
    cinsi: str
    poz: str
    uzunluk: int
    adet: int
    kalite: str = "S235JR"
    notlar: str = ""
    delikler: list = field(default_factory=list)  # ← YENİ (opsiyonel)
```

#### [MODIFY] [parca_controller.py](file:///c:/Users/elekc/OneDrive/Masaüstü/programlar/programlar/GUNCELLEME/kesim_qt_build/controllers/parca_controller.py)

```python
# Yeni metod:
def nc1_yukle(self, dosyalar: list[str], max_total: int = -1) -> tuple[int, list[str]]:
    """NC1 dosyalarını parse edip parça listesine ekler."""
    from backend.nc1_parser import parse_nc1
    parcalar = []
    hatalar = []
    for dosya in dosyalar:
        try:
            veri = parse_nc1(dosya)
            parcalar.append(veri)  # delikler dahil
        except Exception as e:
            hatalar.append(f"{dosya}: {e}")
    # Parça listesine ekle (mevcut excel_yukle mantığıyla aynı)
    ...
```

#### [MODIFY] [ui_parca.py](file:///c:/Users/elekc/OneDrive/Masaüstü/programlar/programlar/GUNCELLEME/kesim_qt_build/frontend/ui_parca.py)

- Toolbar'a **"🔩 NC1 İçe Aktar"** butonu eklenir (Excel butonunun yanına)
- `QFileDialog` ile birden fazla `.nc1` dosyası veya klasör seçilebilir
- Drag & Drop desteğine `.nc1` uzantısı eklenir
- İçe aktarım sonrası kaç dosya okunduğu ve kaç delik bulunduğu `toast` ile gösterilir

---

### Faz 3 — Delik Planı Sayfası & Raporlama

#### [NEW] [ui_delik_plani.py](file:///c:/Users/elekc/OneDrive/Masaüstü/programlar/programlar/GUNCELLEME/kesim_qt_build/frontend/ui_delik_plani.py)

Yeni sidebar sayfası — Optimizasyondan sonra görüntülenir:

- **Profil seçici** (ComboBox): Delikli profilleri listeler
- **Çubuk bazlı delik tablosu**: Kesim planındaki her çubuk için hangi parçanın hangi deliklerinin nerede olduğu
- **2D görsel çizim** (QPainter): Profil kesiti üzerinde deliklerin konumları
- **Export butonları**: PDF ve Text formatında delik programı

#### [NEW] [delik_controller.py](file:///c:/Users/elekc/OneDrive/Masaüstü/programlar/programlar/GUNCELLEME/kesim_qt_build/controllers/delik_controller.py)

- Optimizasyon sonucu (hangi çubukta hangi parça var) + parça delik bilgilerini birleştirir
- Her çubuğun toplam delik listesini oluşturur (parça offseti + delik X konumu)
- PDF ve Text rapor üretimi

#### [MODIFY] [main.py](file:///c:/Users/elekc/OneDrive/Masaüstü/programlar/programlar/GUNCELLEME/kesim_qt_build/main.py)

```python
# Sidebar butonlarına ekleme (~satır 305):
(tr("sidebar_delik_plani"), "delik_plani"),

# Frame kayıtlarına ekleme (~satır 460):
self.frames["delik_plani"] = DelikPlaniPage(self.stack, self)

# Klavye kısayolu (~satır 549):
("Ctrl+5", lambda: self.show_page("delik_plani")),
```

---

## Uygulama Sırası

### Faz 1 — NC1 Parser
- [ ] `backend/nc1_parser.py` oluştur
- [ ] Header parsing (satır 1-22: poz, kalite, adet, profil, uzunluk)
- [ ] BO blok parsing (delik bilgileri: yüzey, X, Y, çap)
- [ ] AK blok parsing (kontur — kaydet, şimdilik kullanma)
- [ ] Klasör ve çoklu dosya desteği
- [ ] Encoding fallback (UTF-8 → Latin-1 → CP1254)
- [ ] Birim testi

### Faz 2 — Veri Modeli & UI Entegrasyon
- [ ] `DelikItem` dataclass oluştur
- [ ] `ParcaItem`'a `delikler` alanı ekle (opsiyonel, geriye uyumlu)
- [ ] `ParcaController.nc1_yukle()` metodu ekle
- [ ] `ui_parca.py`'a NC1 butonu ekle
- [ ] Drag & Drop'a `.nc1` desteği ekle
- [ ] Mevcut Excel import'un çalıştığını doğrula

### Faz 3 — Delik Planı Sayfası
- [ ] `frontend/ui_delik_plani.py` oluştur
- [ ] `controllers/delik_controller.py` oluştur
- [ ] `main.py`'a sidebar butonu ve sayfa kaydı ekle
- [ ] Çubuk bazlı delik programı hesaplama
- [ ] 2D görsel profil çizimi (QPainter)
- [ ] PDF delik planı raporu
- [ ] Text delik kartı

---

## Verification Plan

### Automated Tests
- `E-378.nc1` dosyası ile `parse_nc1()` doğrulaması
- Mevcut `pytest tests/` testlerinin geçtiğini kontrol
- Excel import'un bozulmadığını test

### Manual Verification
- `E-378.nc1` import sonrası: Poz=378, IPE120, 760mm, 2 adet, S275JR, 4 delik kontrolü
- Optimizasyon sonrası delik planının doğru çubuk eşlemesi
- Mevcut programın normal açılıp kapanması
