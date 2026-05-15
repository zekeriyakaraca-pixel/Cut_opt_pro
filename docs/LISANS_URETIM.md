# CutOpt Pro — Lisans Üretim Kılavuzu

> **Geliştiriciler İçin** | Versiyon 1.0 | 24.03.2026

---

## 🔐 Güvenlik Uyarısı

⚠️ **ÖNEMLİ:** Bu dosyada anlatılan işlemler **sadece yetkili geliştiriciler** tarafından yapılmalıdır.

- `private_key.pem` dosyası **asla** dağıtılmamalı
- `private_key.pem` güvenli bir yerde saklanmalı (şifreli disk, password manager, vb.)
- `private_key.pem` kaybolursa **tüm lisanslar geçersiz** olur

---

## 📋 İçindekiler

1. [İlk Kurulum](#ilk-kurulum)
2. [Lisans Üretimi](#lisans-üretimi)
3. [Müşteri Desteği](#müşteri-desteği)
4. [Güvenlik ve Yedekleme](#güvenlik-ve-yedekleme)

---

## İlk Kurulum

### 1. Bağımlılıkları Kur

```bash
pip install cryptography
```

### 2. RSA Key Pair Üret (Sadece İlk Seferde)

```bash
python tools/keygen.py --gen-keys
```

**Çıktı:**
```
[*] RSA Key Pair Uretiliyor (2048-bit)...
[OK] Private Key: C:\...\kesim_qt_build\keys\private_key.pem
[OK] Public Key:  C:\...\kesim_qt_build\keys\public_key.pem

[!] UYARI: private_key.pem dosyasini GUVENLI bir yerde saklayin!
   Bu anahtar asla musteriye veya uygulamaya gomulmemelidir.
```

**Önemli:**

- ✅ `public_key.pem` — Uygulamaya gömülü, dağıtılabilir
- ❌ `private_key.pem` — **ASLA** dağıtılmamalı, sadece lisans üretiminde kullanılır

### 3. Public Key'i Uygulamaya Gömme

Public key zaten `backend/utils/license_manager.py` içine gömülüdür. Yeni key üretirseniz dosyayı güncellemeniz gerekir:

```python
# backend/utils/license_manager.py
PUBLIC_KEY_PEM = """-----BEGIN PUBLIC KEY-----
[YENİ PUBLIC KEY İÇERİĞİ]
-----END PUBLIC KEY-----"""
```

---

## Lisans Üretimi

### Müşteriden Gerekli Bilgiler

Lisans oluşturmadan önce müşteriden şu bilgileri alın:

1. **Makine ID** — Müşteri `python tools/keygen.py --show-machine-id` komutunu çalıştırarak gönderir
2. **Müşteri Bilgileri:**
   - Firma Adı
   - E-posta
   - Lisans Planı (Trial / Basic / Professional)
   - Süre (gün cinsinden)

---

### İnteraktif Lisans Üretimi

```bash
python tools/keygen.py --create-license
```

**Örnek Oturum:**

```
============================================================
  CutOpt Pro -- Lisans Dosyasi Uretici
============================================================

Lisans No (orn. COP-2026-00001): COP-2026-12345
Musteri Adi: Acme Metal San. Tic. Ltd.
E-posta: info@acmemetal.com

Makine ID iki sekilde girilebilir:
  1. Musterinin bilgisayarindan 'python tools/keygen.py --show-machine-id' ciktisi
  2. Bos birakirsaniz -> BU bilgisayarin ID'si kullanilir (test icin)
Makine ID (bos=bu bilgisayar): a1b2c3d4e5f6g7h8

Plan secenekleri:
  1. trial
  2. basic
  3. professional
Plan (1/2/3): 3

Lisans suresi (gun, orn. 365): 365

[OK] Lisans dosyasi olusturuldu!
   C:\...\kesim_qt_build\COP-2026-12345.lic

--- Lisans Ozeti ---
  Musteri: Acme Metal San. Tic. Ltd.
  E-posta: info@acmemetal.com
  Plan: PROFESSIONAL
  Makine ID: a1b2c3d4e5f6g7h8
  Son Kullanma: 2027-03-24
  Ozellikler: {
    "max_proje": -1,
    "max_parca": -1,
    "excel_export": true,
    "pdf_export": true,
    "drive_sync": true,
    "batch_import": true
}
```

---

### Otomatik Test Lisansları

Geliştirme ve test için:

```bash
python tools/create_test_licenses.py
```

Bu komut otomatik olarak 3 lisans oluşturur:

1. **COP-2026-DEV001.lic** — Professional (1 yıl)
2. **COP-2026-BASIC001.lic** — Basic (1 yıl)
3. **COP-2026-TRIAL001.lic** — Trial (15 gün)

⚠️ **Not:** Bu lisanslar mevcut bilgisayarınızın makine ID'si ile oluşturulur.

---

## Müşteri Desteği

### Makine ID Öğrenme (Müşteri Tarafından)

Müşteriye şu talimatı gönderin:

```
1. Komut satırını açın (CMD veya Terminal)
2. CutOpt Pro dizinine gidin
3. Şu komutu çalıştırın:

   python tools/keygen.py --show-machine-id

4. Çıkan Makine ID'yi bize gönderin
```

**Örnek Çıktı:**

```
============================================================
  Bu Bilgisayarin Makine Kimligi
============================================================

  Makine ID: a1b2c3d4e5f6g7h8

Bu ID'yi lisans dosyasi olusturuken kullanin.
```

---

### Lisans Gönderimi

Lisans dosyasını müşteriye gönderdikten sonra şu talimatı ekleyin:

```
Lisans Aktivasyon Adımları:

1. Ekteki .lic dosyasını indirin
2. CutOpt Pro'yu başlatın
3. Lisans aktivasyon ekranında "Lisans Dosyası Seç" butonuna tıklayın
4. İndirdiğiniz .lic dosyasını seçin
5. "Lisansı Aktive Et" butonuna tıklayın
6. Program yeniden başlayacak ve lisansınız aktif olacak

Sorun yaşarsanız .lic dosyasını program dizinine "license.lic" adıyla
kopyalayıp programı yeniden başlatabilirsiniz.
```

---

### Donanım Değişikliği / Lisans Transferi

**Müşteri bilgisayarını değiştirirse:**

1. Yeni bilgisayarın makine ID'sini alın
2. Aynı lisans bilgileri ile **yeni lisans dosyası** oluşturun
3. Eski lisansı kayıttan silin (opsiyonel — database kullanıyorsanız)

⚠️ **Not:** Eski lisans dosyası yeni bilgisayarda **çalışmaz** (makine ID farklı).

---

## Güvenlik ve Yedekleme

### Private Key Yedekleme

**Önerilen Yöntem:**

1. **Şifreli USB Disk**
   ```bash
   # Private key'i şifreli USB'ye kopyala
   copy keys\private_key.pem E:\BACKUP\cutopt_private_key.pem
   ```

2. **Password Manager** (1Password, Bitwarden, vb.)
   - Dosya içeriğini güvenli nota kaydet
   - Kategori: "SSH Keys" veya "Secure Notes"

3. **Şifreli Cloud Yedekleme**
   - Önce şifrele (7zip, VeraCrypt, vb.)
   - Sonra buluta yükle

### Private Key Kaybı

❌ **Private key kaybedilirse:**

- Yeni lisans üretemezsiniz
- **Çözüm:** Yeni key pair oluştur + uygulamayı yeni public key ile güncelle + müşterilere yeni lisans gönder

---

## Lisans Dosyası Formatı

`.lic` dosyası JSON formatındadır:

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
  "imza": "base64_encoded_rsa_signature..."
}
```

### Alan Açıklamaları

| Alan | Açıklama |
|------|----------|
| `lisans_no` | Benzersiz lisans numarası (COP-YYYY-XXXXX) |
| `musteri_adi` | Müşteri firma adı |
| `email` | İletişim e-postası |
| `makine_id` | 16 haneli SHA256 hash (anakart + CPU) |
| `son_kullanma` | YYYY-MM-DD formatında tarih |
| `plan` | trial \| basic \| professional |
| `ozellikler` | Tier bazlı özellik anahtarları |
| `imza` | RSA-PSS imzası (Base64) |

---

## Plan Özellikleri

### Trial

```json
{
  "max_proje": 5,
  "max_parca": 100,
  "excel_export": false,
  "pdf_export": false,
  "drive_sync": false,
  "batch_import": false
}
```

### Basic

```json
{
  "max_proje": -1,
  "max_parca": -1,
  "excel_export": true,
  "pdf_export": true,
  "drive_sync": false,
  "batch_import": false
}
```

### Professional

```json
{
  "max_proje": -1,
  "max_parca": -1,
  "excel_export": true,
  "pdf_export": true,
  "drive_sync": true,
  "batch_import": true
}
```

> **-1** değeri "sınırsız" anlamına gelir.

---

## Gelişmiş Konular

### Özel Lisans Planı

Standart dışı bir plan oluşturmak için `keygen.py` içinde özelleştirme yapabilirsiniz:

```python
# Örnek: Custom plan
ozellikler = {
    "max_proje": 10,      # Özel limit
    "max_parca": 500,
    "excel_export": True,
    "pdf_export": True,
    "drive_sync": False,
    "batch_import": True,
    "custom_feature": True  # Yeni özellik
}
```

### Lisans Veritabanı

Müşteri lisanslarını takip etmek için basit bir Excel/CSV veritabanı oluşturabilirsiniz:

| Lisans No | Müşteri | Makine ID | Plan | Başlangıç | Bitiş | Durum |
|-----------|---------|-----------|------|-----------|-------|-------|
| COP-2026-00001 | ABC Metal | a1b2c3d4... | Professional | 2026-03-24 | 2027-03-24 | Aktif |

---

## Sorun Giderme

### "cryptography paketi bulunamadı"

```bash
pip install cryptography
```

### "private_key.pem bulunamadı"

İlk kurulum adımlarını tekrarlayın:

```bash
python tools/keygen.py --gen-keys
```

---

## Kod Obfuscation (Ticari Dağıtım İçin)

Ticari ürün dağıtımı yaparken **PyArmor** veya **Cython** ile kod koruma **zorunludur**:

### PyArmor ile Koruma

```bash
pip install pyarmor
pyarmor gen --recursive backend/utils/license_manager.py
```

Bu, `license_manager.py` dosyasını reverse engineering'e karşı korur.

---

> **CutOpt Pro Lisans Sistemi** — RSA + Makine Kilidi
> © 2026 — Tüm hakları saklıdır.
