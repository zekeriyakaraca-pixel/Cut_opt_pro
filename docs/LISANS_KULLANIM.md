# CutOpt Pro — Lisans Kullanım Kılavuzu

> **Kullanıcılar İçin** | Versiyon 1.0 | 24.03.2026

---

## 📋 İçindekiler

1. [Lisans Hakkında](#lisans-hakkında)
2. [Trial Modu](#trial-modu)
3. [Lisans Aktivasyonu](#lisans-aktivasyonu)
4. [Planlar ve Özellikler](#planlar-ve-özellikler)
5. [Sorun Giderme](#sorun-giderme)

---

## Lisans Hakkında

CutOpt Pro, güvenli **RSA imzalı lisans sistemi** kullanır. Lisansınız:

- ✅ **Makineye özel** — Sadece satın aldığınız bilgisayarda çalışır
- ✅ **Offline çalışır** — İnternet bağlantısı gerektirmez
- ✅ **Güvenli** — RSA 2048-bit şifreleme ile korunur
- ✅ **Esnek planlar** — Trial, Basic ve Professional seçenekleri

---

## Trial Modu

### Otomatik Trial

İlk kez çalıştırdığınızda CutOpt Pro otomatik olarak **15 günlük trial** modunda başlar.

**Trial Kısıtlamaları:**

| Özellik | Trial Limiti |
|---------|--------------|
| Proje Sayısı | Maksimum 5 |
| Parça Sayısı | Maksimum 100 |
| Excel Export | ❌ Yok |
| PDF Export | ❌ Yok |
| Sadece TXT Export | ✅ Var |

### Trial Süresi Kontrolü

Trial süreniz uygulama başladığında status bar'da gösterilir:

```
🟡 Trial Modu — 15 gün kaldı
```

---

## Lisans Aktivasyonu

### Adım 1: Lisans Dosyası Edinme

1. Satıcınızdan lisans satın alın
2. Makine ID'nizi satıcıya bildirin:
   - **Nereden bulabilirim?**
     - Lisans aktivasyon ekranında "Makine Kimliği" bölümünde görünür
     - Komut satırından: `python tools/keygen.py --show-machine-id`

3. Satıcınız size `.lic` uzantılı lisans dosyası gönderecektir

### Adım 2: Lisansı Yükleme

#### Yöntem A: Otomatik Dialog (İlk Çalıştırma)

1. Programı başlattığınızda lisans aktivasyon ekranı açılır
2. **"Lisans Dosyası Seç (.lic)"** butonuna tıklayın
3. İndirdiğiniz `.lic` dosyasını seçin
4. Lisans bilgileri önizleme alanında görünecektir
5. **"Lisansı Aktive Et"** butonuna tıklayın
6. Başarılı mesajını gördükten sonra program yeniden başlayacaktır

#### Yöntem B: Manuel Kopyalama

1. `.lic` dosyasını program ana dizinine `license.lic` adıyla kopyalayın:
   ```
   C:\Program Files\CutOptPro\license.lic
   ```
2. Programı yeniden başlatın

### Adım 3: Doğrulama

Başarılı aktivasyondan sonra:

- ✅ Lisans planınız (Professional/Basic) sidebar'da gösterilir
- ✅ Tüm özellikler kilidi açılır
- ✅ Kısıtlamalar kaldırılır

---

## Planlar ve Özellikler

### 🟢 Professional Plan

**Tam Özellikler — Sınırsız Kullanım**

| Özellik | Durum |
|---------|-------|
| Proje Sayısı | ♾️ Sınırsız |
| Parça Sayısı | ♾️ Sınırsız |
| Excel Export | ✅ Var |
| PDF Export | ✅ Var |
| Drive Sync | ✅ Var |
| Batch Import | ✅ Var |

### 🔵 Basic Plan

**Temel Özellikler**

| Özellik | Durum |
|---------|-------|
| Proje Sayısı | ♾️ Sınırsız |
| Parça Sayısı | ♾️ Sınırsız |
| Excel Export | ✅ Var |
| PDF Export | ✅ Var |
| Drive Sync | ❌ Yok |
| Batch Import | ❌ Yok |

### 🟡 Trial Plan

**15 Gün Deneme**

| Özellik | Durum |
|---------|-------|
| Proje Sayısı | 5 |
| Parça Sayısı | 100 |
| Excel Export | ❌ Yok |
| PDF Export | ❌ Yok |
| Drive Sync | ❌ Yok |
| Batch Import | ❌ Yok |

---

## Sorun Giderme

### ❌ "Lisans imzası geçersiz"

**Sebep:** Lisans dosyası bozuk veya değiştirilmiş

**Çözüm:**
1. Lisans dosyasını satıcınızdan yeniden isteyin
2. İndirme sırasında dosyanın bozulmadığından emin olun
3. Antivirüs yazılımınızı geçici olarak devre dışı bırakıp tekrar deneyin

---

### ❌ "Bu lisans farklı bir bilgisayar içindir"

**Sebep:** Lisans başka bir bilgisayar için oluşturulmuş

**Çözüm:**
1. Makine ID'nizi kontrol edin:
   ```bash
   python tools/keygen.py --show-machine-id
   ```
2. Bu ID ile satıcınızdan yeni lisans isteyin

---

### ❌ "Lisans süresi doldu"

**Sebep:** Lisansınızın geçerlilik süresi bitmiş

**Çözüm:**
1. Satıcınızla iletişime geçerek lisansınızı yenileyin
2. Yeni `.lic` dosyasını yukarıdaki adımlarla yükleyin

---

### ⚠️ Bilgisayar Değişikliği

**Donanım değişikliği (anakart değişimi vb.) lisansı geçersiz kılar.**

**Çözüm:**
1. Yeni makine ID'nizi alın
2. Satıcınıza bildirin
3. Yeni lisans dosyası talep edin

---

### 📞 Destek

Lisans ile ilgili sorunlar için:

- **E-posta:** info@cutopro.com
- **Telefon:** 0553 587 54 96

---

## 🔒 Güvenlik Notları

- ✅ Lisans dosyanızı (`license.lic`) yedekleyin
- ⚠️ Lisans dosyanızı başkalarıyla paylaşmayın
- ⚠️ `.lic` dosyasını elle düzenlemeyin (imza geçersiz olur)

---

> **CutOpt Pro** — Profesyonel Kesim Optimizasyon Yazılımı
> © 2026 Tüm hakları saklıdır.
