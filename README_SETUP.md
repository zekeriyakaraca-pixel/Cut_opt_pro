# CutOpt Pro v2.0 - Kurulum ve Kullanım Kılavuzu

## Hoş Geldiniz! 🎉

**CutOpt Pro**, profesyonel malzeme kesim optimizasyonu için geliştirilmiş, Türkçe ve İngilizce destekli, tam özellikli bir masaüstü uygulamasıdır.

---

## 📋 Özellikler

### ✨ Temel Özellikler
- **Gelişmiş Optimizasyon**: Branch & Bound, Genetik Algoritma, Greedy ve Column Generation
- **Çoklu Proje Yönetimi**: Sınırsız proje ve şablon desteği
- **Otomatik Kayıt**: Her 5 dakikada otomatik yedekleme
- **Kurtarma Sistemi**: Beklenmedik kapanmalarda veri kurtarma
- **Çoklu Dil**: Türkçe ve İngilizce arayüz (anında geçiş)

### 📊 Raporlama
- **Excel Export**: Detaylı tablolar ve grafikler
- **PDF Export**:
  - Kesim Kartları (QR kodlu)
  - Görsel Kesim Planları
  - Malzeme Listeleri
- **TXT Export**: Operatör kartları ve raporlar
- **JSON/XML/CSV**: Veri entegrasyonu için

### 🎨 Kullanıcı Arayüzü
- Modern ve sezgisel Qt6 tabanlı arayüz
- Koyu tema (göz dostu)
- Dashboard ve istatistikler
- Canlı grafikler (PySide6.QtCharts)
- Klavye kısayolları
  - `Ctrl+1-4`: Sayfa geçişi
  - `Ctrl+S`: Kaydet
  - `Ctrl+Z/Y`: Geri al / Yinele
  - `Ctrl+E`: Excel export
  - `Ctrl+P`: PDF export
  - `F5`: Yenile

---

## 🚀 Kurulum

### Sistem Gereksinimleri
- **İşletim Sistemi**: Windows 7 SP1 veya üzeri (Windows 10/11 önerilir)
- **İşlemci**: Intel/AMD 1.5 GHz veya üzeri
- **RAM**: 4 GB (8 GB önerilir)
- **Disk Alanı**: 500 MB boş alan
- **Ekran Çözünürlüğü**: 1280x720 minimum (1920x1080 önerilir)

### Kurulum Adımları

1. **Setup dosyasını çalıştırın**
   - `CutOptPro_v2.0_Setup.exe` dosyasına çift tıklayın
   - Windows Defender uyarısı gelirse "Daha fazla bilgi" → "Yine de çalıştır"

2. **Kurulum sihirbazını takip edin**
   - Dil seçin (Türkçe / English)
   - Kurulum konumunu seçin (varsayılan: `C:\Program Files\CutOpt Pro`)
   - Masaüstü kısayolu oluşturma (opsiyonel)

3. **Kurulum tamamlandı!**
   - "CutOpt Pro'yu Çalıştır" seçeneğini işaretleyin
   - İlk açılışta lisans aktivasyonu yapın

---

## 🔐 Lisans Aktivasyonu

CutOpt Pro, 3 lisans planı sunar:

### 📦 Lisans Planları

| Plan | Proje | Parça | Excel/PDF | Drive Sync | Süre | Fiyat |
|------|-------|-------|-----------|------------|------|-------|
| **Trial** | 5 | 100 | Yok | Yok | 15 gün | Ücretsiz |
| **Professional** | Sınırsız | Sınırsız | Var | Var | Sonsuz (tek bilgisayar) | 5.000 ₺ |

### Aktivasyon Adımları

1. **İlk Açılış**
   - Program otomatik olarak **15 günlük Trial** modunda başlar
   - Ekranın üstünde turuncu uyarı bandı görünür (kalan gün, proje ve parça kotası)
   - Durum çubuğunda **Makine ID**'niz görüntülenir — lisans satın almak için bu bilgi gereklidir

2. **Lisans Edinme (Professional — 5.000 ₺)**
   - Durum çubuğundaki **Makine ID**'yi kopyalayın
   - `info@cutopro.com` adresine veya **0553 587 54 96** numarasına gönderin
   - Ödeme sonrası makine kimliğinize özel `.lic` dosyası oluşturularak tarafınıza iletilir

3. **Lisans Yükleme**
   - Turuncu banddaki **"Lisans Satın Al"** butonuna tıklayın veya program açılışında lisans ekranını kullanın
   - **"Lisans Dosyası Seç (.lic)"** butonuna tıklayın
   - Gönderilen `.lic` dosyasını seçin ve **"Lisansı Aktive Et"** butonuna tıklayın

4. **Başarılı Aktivasyon**
   - Turuncu uyarı bandı kaybolur
   - Tüm özellikler açılır (sınırsız proje/parça, Excel/PDF, Drive Sync)

---

## 📖 Kullanım Kılavuzu

### İlk Adımlar

#### 1. Proje Oluşturma
```
Sol Menü → Projeler → Yeni Proje
- Proje adı girin
- Firma bilgilerini doldurun (opsiyonel)
```

#### 2. Stok Ekleme
```
Sol Menü → Stok Yönetimi
- "Yeni Stok" butonuna tıklayın
- Profil tipi seçin (U, Kutu, Boru, L, vb.)
- Boyutları girin (boy, genişlik, kalınlık)
- Adeti belirtin
```

#### 3. Parça Tanımlama
```
Sol Menü → Parça Yönetimi
- "Yeni Parça" butonuna tıklayın
- Parça boyutlarını girin
- Kesim açısı ve fire payı belirtin
- Adeti girin
```

#### 4. Optimizasyon Çalıştırma
```
Sol Menü → Optimizasyon
- Algoritma seçin:
  • Greedy (Hızlı, orta verimli)
  • Branch & Bound (Yavaş, çok verimli)
  • Genetik (Dengeli)
  • Column Generation (Büyük işler için)
- "Optimizasyonu Başlat" butonuna tıklayın
- Sonuçları inceleyin
```

#### 5. Rapor Alma
```
Optimizasyon → Export Menüsü
- Excel: Ctrl+E veya "Excel Export" butonu
- PDF: Ctrl+P veya "PDF Export" menüsü
  → Kesim Kartı
  → Görsel Plan
  → Malzeme Listesi
```

---

## 🛠️ Gelişmiş Özellikler

### Çoklu Proje Yönetimi
- **Projeler** menüsünden yeni proje oluşturun
- Projeler arası hızlı geçiş yapın
- Proje şablonları kaydedin ve tekrar kullanın

### Otomatik Yedekleme
- Her 5 dakikada bir otomatik kayıt
- Beklenmedik kapanmalarda kurtarma
- Manuel yedek alma: **Sol Menü → Yedekler**

### Bulut Senkronizasyonu (Opsiyonel)
```python
# Google Drive entegrasyonu için:
# backend/drive_sync.py dosyasını yapılandırın
# credentials.json dosyasını ekleyin
```

---

## ❓ Sık Sorulan Sorular (SSS)

### Teknik Sorular

**S: Program açılmıyor / hata veriyor**
C:
- Windows Defender'ı geçici olarak kapatın
- Antivirüs yazılımınızda CutOptPro'yu beyaz listeye ekleyin
- Kurulum klasörüne yazma izni verin
- Loglara bakın: `%APPDATA%\CutOptPro\logs\app.log`

**S: Excel export çalışmıyor**
C:
- Excel export için Microsoft Excel kurulu olmasına gerek yoktur (program kendi üretir)
- Dosya yolunda Türkçe karakter olmamalı
- Professional lisans gerekir (Trial'da Excel export yoktur)

**S: Optimizasyon çok yavaş**
C:
- Greedy algoritmasını deneyin (en hızlı)
- Parça ve stok sayısını azaltın
- Daha güçlü bir bilgisayar kullanın

**S: Lisans hatası alıyorum**
C:
- Lisans sistemi **tamamen çevrimdışı** çalışır, internet gerekmez
- Sistem tarih/saatini doğru ayarlayın (Trial süre hesabı için önemli)
- `.lic` dosyasının elle düzenlenmediğinden emin olun (imza bozulur)
- "Bu lisans farklı bir bilgisayar içindir" hatası için satıcınızdan yeni lisans isteyin

### Kullanım Soruları

**S: Hangi algoritma en iyisi?**
C:
- **Hızlı iş için**: Greedy
- **Küçük işler (<50 parça)**: Branch & Bound
- **Orta işler**: Genetik
- **Büyük işler (>200 parça)**: Column Generation

**S: Fire oranını nasıl ayarlarım?**
C:
- Stok eklerken "Fire Payı (%)" alanını doldurun
- Her stok için farklı fire belirleyebilirsiniz

**S: QR kodları neye yarar?**
C:
- PDF kesim kartlarında her kesim için QR kod üretilir
- Mobil cihazlarla tarayarak kesim detaylarına erişin

---

## 📞 Destek ve İletişim

### Teknik Destek
- **E-posta**: info@cutopro.com
- **Telefon**: 0553 587 54 96
- **Çalışma Saatleri**: Hafta içi 09:00-18:00

---

## 🔄 Güncelleme

Program otomatik güncelleme kontrolü yapar. Yeni sürüm çıktığında bildirim alırsınız.

**Manuel güncelleme:**
1. Eski sürümü kaldırın (proje verileriniz korunur)
2. Yeni setup dosyasını çalıştırın
3. Kurulumu tamamlayın
4. `.lic` lisans dosyanızı yeni kurulum dizinine kopyalayın (aynı bilgisayarda lisansınız geçerliliğini korur)

---

## 📜 Lisans ve Yasal

**CutOpt Pro v2.0**
Copyright © 2024-2026 CutOpt Solutions
Tüm hakları saklıdır.

Bu yazılım, CutOpt Solutions'ın ticari bir ürünüdür.
Lisans sözleşmesi için: [LICENSE.txt](LICENSE.txt)

**Kullanım Koşulları:**
- Lisans sadece tek bir bilgisayarda geçerlidir
- Kaynak kodunu tersine mühendislik yasaktır
- Ticari kullanım için geçerli lisans gereklidir

---

---

## 🚨 Sorun Giderme

### Log Dosyaları
Hata durumunda log dosyalarını kontrol edin:
```
Windows: %APPDATA%\CutOptPro\logs\app.log
Klasör: C:\Users\[KullanıcıAdı]\AppData\Roaming\CutOptPro\logs
```

### Ortak Hatalar ve Çözümleri

**Hata: "PySide6 modülü bulunamadı"**
```
Çözüm: Program zaten PySide6 içerir. Yeniden kurun.
```

**Hata: "Lisans doğrulanamadı"**
```
Çözüm:
1. Sistem tarih/saatini doğru ayarlayın
2. .lic dosyasının bozulmadığını kontrol edin (antivirüs bazen bloklar)
3. Antivirüs'ü geçici kapatıp tekrar deneyin
4. Sorun devam ederse satıcınızdan yeni lisans dosyası isteyin
Not: Lisans sistemi internet bağlantısı gerektirmez.
```

**Hata: "Veri kaydedilemedi"**
```
Çözüm:
1. Klasör izinlerini kontrol edin
2. Disk alanınızı kontrol edin
3. Antivirüs yazılımını kontrol edin
```

---

## 🌟 İpuçları ve Püf Noktaları

### Performans İyileştirme
- Gereksiz stok ve parçaları silin
- Proje şablonları kullanın
- Düzenli yedek temizliği yapın

### Verimli Çalışma
- Klavye kısayollarını kullanın
- Toplu import için Excel kullanın
- Dashboard istatistiklerini takip edin

### Veri Güvenliği
- Düzenli yedek alın
- Önemli projeleri export edin
- Bulut senkronizasyonunu aktif edin

---

## 📋 Versiyon Geçmişi

### v2.0 (2026-03-24) - GÜNCEL
- ✨ Qt6 tabanlı modern arayüz
- ✨ Çoklu proje yönetimi
- ✨ Otomatik kayıt ve kurtarma
- ✨ Lisans sistemi
- ✨ İki dilli destek (TR/EN)
- 🔧 Performans iyileştirmeleri

### v1.5 (2025-12-15)
- Excel/PDF export
- Dashboard ekranı
- Yedekleme sistemi

### v1.0 (2025-06-01)
- İlk stabil sürüm
- Temel optimizasyon algoritmaları

---

**CutOpt Pro kullandığınız için teşekkür ederiz!** 🙏

Başarılı projeler dileriz! 🚀

---

*Son güncelleme: 2026-03-31*
*Versiyon: 2.0*
