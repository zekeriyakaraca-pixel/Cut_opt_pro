# CutOpt Pro — Lisans Mekanizması Planı

> Oluşturulma: 24.03.2026 | Versiyon: v1.0 | Durum: 📋 Planlandı

---

## Mevcut Durum

Projede şu anda hiçbir lisans kodu bulunmamaktadır. `backend/utils/` klasörü modüler yapısıyla yeni bir `license_manager.py` eklemek için idealdir.

---

## Lisanslama Yaklaşımları Karşılaştırması

| Yaklaşım | İnternet | Güvenlik | Karmaşıklık | Maliyet |
|---|---|---|---|---|
| 1. Hash Tabanlı Anahtar | Gerekmez | Düşük | Çok Kolay | Sıfır |
| 2. RSA İmzalı .lic Dosyası | Gerekmez | Orta-Yüksek | Orta | Sıfır |
| 3. Online Aktivasyon (kendi server) | Gerekir | Yüksek | Zor | Server maliyeti |
| 4. 3. Taraf Servis (Keygen.sh vb.) | Gerekir | Çok Yüksek | Kolay | Aylık ücret |
| **5. RSA + Makine Kilidi (Hibrit)** | **İlk aktivasyonda** | **Yüksek** | **Orta** | **Sıfır** |

---

## Seçenek Detayları

### Seçenek 1 — Basit Hash Tabanlı Anahtar

```
CUTOPT-A3F2-B7K9-X1M4-2026
```

- Anahtar `HMAC-SHA256` ile üretilir (gizli key ile)
- Uygulama anahtarı yerel kontrol eder
- **Sorun:** Anahtar paylaşılabilir, makine bağlantısı yok
- **Uygun Durum:** Çok hızlı prototip veya düşük güvenlik ihtiyacı

---

### Seçenek 2 — RSA İmzalı Lisans Dosyası

```json
{
  "lisans_no": "COP-2026-00001",
  "musteri_adi": "ABC Metal San.",
  "email": "info@abcmetal.com",
  "son_kullanma": "2027-03-24",
  "plan": "professional",
  "imza": "base64_rsa_imzasi..."
}
```

- Lisans `.lic` dosyası RSA private key ile imzalanır
- Uygulama sadece **public key** ile doğrular (private key hiç dağıtılmaz)
- İnternet gerekmez, offline çalışır
- `cryptography` kütüphanesi gerekir: `pip install cryptography`

---

### Seçenek 3 — Makine Kilitli + RSA *(Önerilen)*

Seçenek 2'ye ek olarak makine kimliği:

```python
# Makine kimliği — Anakart seri numarası veya Disk Volume ID + CPU (Önerilen)
# NOT: Sadece MAC adresi (uuid.getnode) kullanmak VPN veya ağ adaptörü değişikliklerinde
# geçersiz lisans hatasına sebep olacağı için donanım (Anakart/Disk) odaklı kimleme daha kararlıdır.
import hashlib, platform, subprocess

def get_machine_id():
    # Örnek Windows Anakart Seri No Çekme:
    try:
        # wmic komutu ile anakart seri numarasını alma
        hw_id = subprocess.check_output('wmic baseboard get serialnumber').decode().split('\n')[1].strip()
    except Exception:
        hw_id = platform.node() # Fallback olarak hostname

    raw = f"{hw_id}{platform.processor()}"
    return hashlib.sha256(raw.encode()).hexdigest()[:16]
```

- Lisans bu makineye özel (kararlı donanım verisi ile) üretilir
- Başka bilgisayarda çalışmaz
- Lisans transferi için yeni `.lic` dosyası gerekmez → siz yeni dosya üretirsiniz

**Lisans dosyası formatı (makine kilitli):**

```json
{
  "lisans_no": "COP-2026-00001",
  "musteri_adi": "ABC Metal San.",
  "email": "info@abcmetal.com",
  "makine_id": "a1b2c3d4e5f6g7h8",
  "son_kullanma": "2027-03-24",
  "plan": "professional",
  "ozellikler": {
    "max_proje": -1,
    "max_parca": -1,
    "excel_export": true,
    "pdf_export": true,
    "drive_sync": true,
    "batch_import": true
  },
  "imza": "base64_rsa_imzasi..."
}
```

---

### Seçenek 4 — Üçüncü Taraf Servis (Keygen.sh)

- [keygen.sh](https://keygen.sh) — ücretsiz başlangıç planı, REST API
- Her aktivasyonda internet bağlantısı gerekir
- Lisans iptali anlık yapılabilir
- **Sorun:** Sanayi ortamında internet olmayabilir; dış bağımlılık

---

## Önerilen Plan: Seçenek 3 (RSA + Makine Kilidi)

### Neden Bu Seçenek?

- İnternet bağlantısı **gerekmez** — sanayi ortamında internet olmayabilir
- Ücretsiz, dış servis bağımlılığı yok
- Lisans paylaşımı engellenir (makineye özel)
- Tek ek bağımlılık: `cryptography` kütüphanesi

---

## Tier (Plan) Yapısı

| Plan | Özellikler |
|---|---|
| **Trial** | 15 gün, max 5 proje, max 100 parça, sadece TXT export |
| **Basic** | Sınırsız proje/parça, Excel export, PDF export |
| **Professional** | Basic + Drive Sync, Batch import, tüm özellikler |

---

## Dosya Yapısı

```
kesim_qt_build/
├── backend/utils/
│   └── license_manager.py          ← YENI: Doğrulama, makine ID, tier kontrol
├── frontend/
│   └── dialogs/
│       └── license_dialog.py       ← YENI: Aktivasyon UI (lisans dosyası seç / gir)
├── tools/
│   └── keygen.py                   ← YENI: Sadece geliştirici için, lisans üretici
└── license.lic                     ← Kullanıcının bilgisayarına kopyalanan lisans dosyası
```

---

## Entegrasyon Noktası (main.py)

```python
# __init__ başında, UI yüklenmeden önce:
from backend.utils.license_manager import LicenseManager
from frontend.dialogs.license_dialog import LisansDialogu

lm = LicenseManager()
sonuc = lm.dogrula()

if sonuc.durum == "GECERSIZ":
    dlg = LisansDialogu(parent=self)
    if dlg.exec() != QDialog.DialogCode.Accepted:
        sys.exit()
elif sonuc.durum == "TRIAL":
    self._trial_kisitlari_uygula(sonuc.kalan_gun)
# durum == "GECERLI" → normal başlatma
```

---

## Uygulama Adımları

| # | Görev | Dosya | Açıklama |
|---|-------|-------|----------|
| 1 | RSA key pair üret | `tools/keygen.py` | `private_key.pem` + `public_key.pem` üretir |
| 2 | `LicenseManager` sınıfı | `backend/utils/license_manager.py` | Doğrulama, makine ID, tier sorgu |
| 3 | Aktivasyon dialogu (UI) | `frontend/dialogs/license_dialog.py` | `.lic` dosyası seç veya kopyala açıklaması |
| 4 | `main.py` entegrasyonu | `main.py` | App başlangıcında lisans kontrolü |
| 5 | Tier kısıtları | `main.py` + controller'lar | Trial: proje/parça sınırı, özellik kilidi |
| 6 | Testler | `tests/test_license_manager.py` | Geçerli/geçersiz/süresi dolmuş/yanlış makine |

---

## Güvenlik Analizi

| Risk | Önlem |
|---|---|
| Private key sızması | Key pair sadece geliştiricide tutulur, uygulamaya girmez |
| `.lic` dosyası değiştirme | RSA imzası bunu imkansız kılar |
| Memory dump / Reverse Eng. ile kontrolü silme | PyArmor ile kod obfuscation ticari ürün için **zorunlu** olmalı, veya kritik kodlar (`license_manager.py`) **Cython** ile `.pyd` olarak derlenmeli. |
| Trial süresini uzatmak için sistem saatini geri almak | Kurulum tarihine ek olarak **uygulamanın son çalışma zamanı** şifreli kaydedilir, saat bu zamandan güççükse hile tespit edilir. |
| Lisans dosyasını başka makineye kopyalama | `makine_id` alanı imzanın içindedir, değiştirilemez |
| Offline sistemde lisans iptali (Revocation) | İnternet olmadığı için iptal işlemi zordur. Ömür boyu yerine yıllık/aylık yenilenen kısa süreli abonelik (`son_kullanma`) modeli önerilir. |

---

## Bağımlılıklar

```bash
pip install cryptography   # RSA imzalama için (tek ek paket)
```

Standart kütüphaneden kullanılanlar: `hashlib`, `uuid`, `platform`, `json`, `base64`, `datetime`

---

## Sonraki Adım

Aşağıdaki seçeneklerden birini onaylayın:

- **A)** RSA + Makine Kilidi (Seçenek 3 — tam plan)
- **B)** Sadece basit hash anahtar (Seçenek 1 — daha hızlı, daha az güvenli)
- **C)** Önce Trial modu, lisans validasyonu sonra ekle
