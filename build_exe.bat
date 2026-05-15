@echo off
REM ============================================
REM CutOpt Pro - Build Script
REM ============================================
REM Bu script projeyi .exe haline getirir
REM
REM Gereksinimler:
REM   - Python 3.10+
REM   - PyInstaller: pip install pyinstaller
REM   - Tüm bağımlılıklar: pip install -r requirements.txt
REM ============================================

echo.
echo ========================================
echo   CutOpt Pro - Build Scripti
echo ========================================
echo.

REM Sanal ortam kontrolü
if exist ".venv\Scripts\activate.bat" (
    echo [1/7] Sanal ortam aktive ediliyor...
    call .venv\Scripts\activate.bat
) else (
    echo [!] Uyari: Sanal ortam bulunamadi, sistem Python kullanilacak
)

REM Gerekli modüllerin kontrolü
echo [2/7] Gerekli moduller kontrol ediliyor...
python -c "import PyInstaller" 2>nul
if errorlevel 1 (
    echo [!] PyInstaller bulunamadi, yukleniyor...
    pip install pyinstaller
)

REM Icon oluştur
echo [3/7] Icon dosyasi olusturuluyor...
if not exist "icon.ico" (
    python create_icon.py
    if errorlevel 1 (
        echo [!] Icon olusturulamadi, devam ediliyor...
    )
)

REM Eski build dosyalarını temizle
echo [4/7] Eski build dosyalari temizleniyor...
if exist "build" rmdir /s /q build
if exist "dist" rmdir /s /q dist

REM PyInstaller ile build
echo [5/7] PyInstaller ile executable olusturuluyor...
echo      Bu islem birkaç dakika surebilir...
python -m PyInstaller --clean CutOptPro.spec
if errorlevel 1 (
    echo [X] Build basarisiz!
    pause
    exit /b 1
)

REM README kopyala
echo [6/7] Dokumantasyon kopyalaniyor...
if exist "README_SETUP.md" copy /y README_SETUP.md "dist\CutOptPro\README.txt"

REM Lisans dosyası oluştur (varsa kopyala)
if exist "LICENSE.txt" copy /y LICENSE.txt "dist\CutOptPro\"

echo [7/7] Build tamamlandi!
echo.
echo ========================================
echo   Build BASARILI!
echo ========================================
echo.
echo Cikti klasoru: dist\CutOptPro\
echo Ana dosya: dist\CutOptPro\CutOptPro.exe
echo.
echo Sonraki adim: Inno Setup ile installer olusturun
echo Komut: "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" setup_script.iss
echo.

REM dist klasörünü aç
if exist "dist\CutOptPro" (
    echo Klasor aciliyor...
    start "" "dist\CutOptPro"
)

pause
