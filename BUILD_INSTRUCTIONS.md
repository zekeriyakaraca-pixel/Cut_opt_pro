# CutOpt Pro - Build ve Deployment Rehberi

## 📦 Setup Dosyası Nasıl Oluşturulur?

Bu rehber, CutOpt Pro projesini son kullanıcılar için çalıştırılabilir bir kurulum dosyasına dönüştürme adımlarını açıklar.

---

## 🎯 Genel Bakış

**Süreç Özeti:**
1. ✅ PyInstaller ile .exe oluşturma
2. ✅ Icon ve versiyon bilgisi ekleme
3. ✅ Inno Setup ile kurulum sihirbazı oluşturma
4. ✅ Test ve dağıtım

**Tahmini Süre:** 15-30 dakika (ilk build daha uzun sürebilir)

---

## 📋 Gereksinimler

### Yazılım Gereksinimleri

1. **Python 3.10+**
   - İndirin: https://www.python.org/downloads/
   - Kurulumda "Add Python to PATH" seçeneğini işaretleyin

2. **PyInstaller**
   ```bash
   pip install pyinstaller
   ```

3. **Proje Bağımlılıkları**
   ```bash
   pip install -r requirements.txt
   ```

4. **Inno Setup 6.x** (İsteğe bağlı - kurulum sihirbazı için)
   - İndirin: https://jrsoftware.org/isdl.php
   - Ücretsiz ve açık kaynak

5. **Pillow** (Icon oluşturmak için)
   ```bash
   pip install Pillow
   ```

### Donanım Gereksinimleri
- **RAM**: 8 GB minimum (16 GB önerilir)
- **Disk**: 5 GB boş alan
- **İşlemci**: Çok çekirdekli önerilir (PyInstaller daha hızlı çalışır)

---

## 🚀 Adım Adım Build İşlemi

### Adım 1: Hazırlık

1. **Projeyi temizleyin**
   ```bash
   # Eski build dosyalarını silin
   rmdir /s /q build
   rmdir /s /q dist
   rmdir /s /q __pycache__
   ```

2. **Bağımlılıkları kontrol edin**
   ```bash
   pip list
   # Tüm requirements.txt paketlerinin yüklü olduğundan emin olun
   ```

3. **Test edin**
   ```bash
   python main.py
   # Programın çalıştığından emin olun
   ```

### Adım 2: Icon Oluşturma (İsteğe Bağlı)

```bash
# Otomatik icon oluştur
python create_icon.py
```

**Veya kendi icon'unuzu kullanın:**
- Icon dosyanızı `icon.ico` olarak kaydedin
- Çözünürlük: 256x256 veya daha büyük
- Format: `.ico` (Windows icon)

### Adım 3: PyInstaller Build

**Otomatik Build (Önerilen):**
```bash
# build_exe.bat dosyasını çalıştırın
build_exe.bat
```

**Manuel Build:**
```bash
# Spec dosyasıyla build
pyinstaller --clean CutOptPro.spec

# VEYA doğrudan komutla
pyinstaller --name="CutOptPro" ^
  --onedir ^
  --windowed ^
  --icon=icon.ico ^
  --add-data "backend/i18n;backend/i18n" ^
  main.py
```

**Build Parametreleri Açıklaması:**
- `--onedir`: Tüm dosyaları bir klasörde toplar (önerilir)
- `--onefile`: Tek .exe dosyası oluşturur (daha yavaş başlar)
- `--windowed`: Konsol penceresi göstermez (GUI için)
- `--icon=icon.ico`: Uygulama ikonu
- `--add-data`: Ek dosyaları dahil eder (çeviri dosyaları vb.)

### Adım 4: Build Çıktısını Kontrol Edin

```bash
# dist klasörünü kontrol edin
cd dist\CutOptPro
dir

# Programı test edin
CutOptPro.exe
```

**Kontrol Listesi:**
- ✅ CutOptPro.exe dosyası mevcut
- ✅ Tüm .dll dosyaları mevcut
- ✅ backend/i18n klasörü kopyalanmış
- ✅ Program açılıyor ve çalışıyor

### Adım 5: Inno Setup ile Kurulum Sihirbazı (İsteğe Bağlı)

**Otomatik Kurulum:**
1. Inno Setup'ı yükleyin
2. Komut satırından çalıştırın:
   ```bash
   "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" setup_script.iss
   ```

**Manuel Kurulum:**
1. Inno Setup'ı açın
2. `setup_script.iss` dosyasını açın
3. "Build" → "Compile" tıklayın

**Çıktı:**
- `installer_output\CutOptPro_v2.0_Setup.exe`

### Adım 6: Test

1. **Kurulum Dosyasını Test Edin**
   ```bash
   # Temiz bir Windows VM'de test edin (önerilir)
   # Veya programı kaldırıp yeniden kurun
   ```

2. **Farklı Windows Sürümlerinde Test Edin**
   - Windows 10 (64-bit)
   - Windows 11
   - Windows 7 SP1 (opsiyonel)

3. **Antivirüs Taraması**
   - VirusTotal.com'a yükleyin
   - False positive varsa imzalama gerekebilir

---

## 🔧 Yaygın Sorunlar ve Çözümleri

### Sorun 1: "ModuleNotFoundError"
**Çözüm:**
```bash
# Hidden imports ekleyin
# CutOptPro.spec dosyasında:
hiddenimports = ['eksik_modul_adi']
```

### Sorun 2: Icon görünmüyor
**Çözüm:**
```bash
# Icon dosyasının doğru yolda olduğundan emin olun
icon='icon.ico'  # CutOptPro.spec içinde
```

### Sorun 3: Çeviri dosyaları çalışmıyor
**Çözüm:**
```python
# CutOptPro.spec içinde data paths kontrol edin:
datas = [('backend/i18n', 'backend/i18n')]
```

### Sorun 4: Build çok yavaş
**Çözüm:**
```bash
# UPX kullanın (opsiyonel):
pyinstaller --upx-dir="C:\upx" CutOptPro.spec

# UPX indirin: https://upx.github.io/
```

### Sorun 5: Antivirüs programı siliyor
**Çözüm:**
- **Kod İmzalama:** Dijital sertifika ile imzalayın
- **Beyaz Liste:** Antivirüs'e rapor edin
- **PyInstaller Bootloader:** Kendinizinkini build edin

**Kod İmzalama:**
```bash
# SignTool kullanarak (Windows SDK gerekli)
signtool sign /f "sertifika.pfx" /p "sifre" /t "http://timestamp.verisign.com/scripts/timstamp.dll" CutOptPro.exe
```

---

## 📊 Build Seçenekleri Karşılaştırması

| Özellik | --onedir | --onefile |
|---------|----------|-----------|
| **Hız** | Hızlı başlatma | Yavaş başlatma |
| **Boyut** | ~500 MB | ~200 MB |
| **Güncelleme** | Kolay | Zor |
| **Antivirüs** | Daha az sorun | Daha fazla sorun |
| **Önerilen** | ✅ Evet | ❌ Hayır |

---

## 🎨 Özelleştirme

### Icon Değiştirme
```python
# create_icon.py dosyasını düzenleyin
# Renkleri, boyutları ve şekilleri değiştirin
```

### Versiyon Bilgisi
```
# version_info.txt dosyasını düzenleyin
FileVersion: (2, 0, 0, 0)
ProductVersion: (2, 0, 0, 0)
```

### Kurulum Metinleri
```ini
# setup_script.iss dosyasını düzenleyin
[Messages]
WelcomeLabel2=Özel karşılama mesajı...
```

---

## 📦 Dağıtım

### Dosya Boyutu Azaltma

1. **Gereksiz Modülleri Çıkarın**
   ```python
   # CutOptPro.spec içinde:
   excludes=['tkinter', 'test', 'tests', 'unittest']
   ```

2. **UPX Sıkıştırma Kullanın**
   ```bash
   pyinstaller --upx-dir="C:\upx" CutOptPro.spec
   ```

3. **DLL'leri Optimize Edin**
   ```python
   # Gereksiz Qt DLL'lerini çıkarın
   # spec dosyasında binaries listesini düzenleyin
   ```

### Dağıtım Kanalları

1. **Doğrudan İndirme**
   - Web sitenizde host edin
   - Google Drive / Dropbox paylaşımı

2. **Microsoft Store** (Opsiyonel)
   - MSIX formatına dönüştürün
   - Store'a yükleyin

3. **Chocolatey / Winget** (Gelişmiş)
   - Paket oluşturun ve yayınlayın

---

## 🔐 Güvenlik

### Kod Gizliliği
```bash
# Python bytecode'u şifreleyin
pyinstaller --key="GIZLI_ANAHTAR" CutOptPro.spec
```

### Lisans Koruması
- Lisans dosyaları şifrelenmiş
- RSA imzalama kullanılıyor
- Online doğrulama mevcut

---

## 📈 Performans İyileştirmeleri

### Build Süresi
```bash
# Çok çekirdekli build (deneysel)
set PYINSTALLER_COMPILE_BOOTLOADER=1
pyinstaller --clean CutOptPro.spec
```

### Çalışma Süresi
- Lazy imports kullanın
- Başlangıç kodunu optimize edin
- Gereksiz modülleri yüklemeyin

---

## 🧪 Test Checklist

### Manuel Test
- [ ] Program açılıyor
- [ ] Tüm menüler çalışıyor
- [ ] Proje oluşturma çalışıyor
- [ ] Stok/Parça ekleme çalışıyor
- [ ] Optimizasyon çalışıyor
- [ ] Excel export çalışıyor
- [ ] PDF export çalışıyor
- [ ] Dil değiştirme çalışıyor
- [ ] Lisans sistemi çalışıyor
- [ ] Program kapanışta veri kaydediyor

### Otomatik Test
```bash
# Test suite'i çalıştırın
python -m pytest tests/
```

### Kurulum Testi
- [ ] Kurulum tamamlanıyor
- [ ] Masaüstü kısayolu oluşuyor
- [ ] Başlat menüsüne ekleniyor
- [ ] Kaldırma çalışıyor

---

## 📝 Build Notu Şablonu

Her build için bir not oluşturun:

```markdown
## Build v2.0 - 2026-03-24

### Değişiklikler
- Yeni özellik X eklendi
- Bug Y düzeltildi
- Performans iyileştirmeleri

### Build Bilgisi
- Python: 3.11.5
- PyInstaller: 5.13.0
- PySide6: 6.10.0
- Build Zamanı: 12 dakika
- Build Boyutu: 487 MB

### Test Sonuçları
- Windows 10: ✅ Başarılı
- Windows 11: ✅ Başarılı
- Antivirüs: ✅ Temiz

### Bilinen Sorunlar
- Yok
```

---

## 🎓 İleri Seviye Konular

### Auto-Update Sistemi
```python
# backend/updater.py oluşturun
# GitHub Releases API kullanın
```

### Çoklu Platform
```bash
# Linux için
pyinstaller --onefile main.py

# macOS için
pyinstaller --windowed --icon=icon.icns main.py
```

### Continuous Integration
```yaml
# .github/workflows/build.yml
name: Build
on: [push]
jobs:
  build:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v2
      - run: pip install -r requirements.txt
      - run: pyinstaller CutOptPro.spec
      - uses: actions/upload-artifact@v2
        with:
          name: CutOptPro
          path: dist/
```

---

## ✅ Son Kontrol Listesi

Build öncesi:
- [ ] Tüm değişiklikler commit edildi
- [ ] Versiyon numarası güncellendi
- [ ] CHANGELOG.md güncellendi
- [ ] Test suite geçti

Build sonrası:
- [ ] Exe dosyası çalışıyor
- [ ] Tüm özellikler test edildi
- [ ] Kurulum dosyası oluşturuldu
- [ ] Release notes hazırlandı

Dağıtım:
- [ ] GitHub Release oluşturuldu
- [ ] Web sitesi güncellendi
- [ ] Kullanıcılara duyuru yapıldı

---

## 📞 Yardım

Build sürecinde sorun yaşarsanız:

1. **Logları kontrol edin**
   ```
   build\CutOptPro\warn-CutOptPro.txt
   ```

2. **PyInstaller dokümantasyonuna bakın**
   - https://pyinstaller.org/en/stable/

3. **Stack Overflow'da arayın**
   - Tag: [pyinstaller] [pyside6]

4. **Destek alın**
   - E-posta: info@cutopro.com
   - Telefon: 0553 587 54 96

---

**Build işleminizde başarılar dileriz!** 🚀

*Son güncelleme: 2026-03-24*
