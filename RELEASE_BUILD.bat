@echo off
REM ════════════════════════════════════════════════════════════════
REM CutOpt Pro - RELEASE BUILD SCRIPT
REM ════════════════════════════════════════════════════════════════
REM Bu script projeyi son kullanıcı için hazır hale getirir
REM ════════════════════════════════════════════════════════════════

color 0A
title CutOpt Pro - Release Build

echo.
echo ════════════════════════════════════════════════════════════════
echo   CutOpt Pro v2.0.3 - RELEASE BUILD
echo ════════════════════════════════════════════════════════════════
echo.
echo   Bu script şunları yapacak:
echo   [1] Icon oluşturacak
echo   [2] Projeyi .exe'ye dönüştürecek
echo   [3] Inno Setup ile kurulum dosyası oluşturacak
echo   [4] RELEASE klasörüne tüm dosyaları toplayacak
echo.
echo ════════════════════════════════════════════════════════════════
echo.

pause

REM ══════════════════════════════════════════════════════════════
REM ADIM 0: SANAL ORTAM KONTROLÜ
REM ══════════════════════════════════════════════════════════════
echo.
echo [0/8] Sanal ortam kontrol ediliyor...

if exist ".venv\Scripts\activate.bat" (
    echo   ^> Sanal ortam bulundu, aktive ediliyor...
    call .venv\Scripts\activate.bat
) else (
    echo   ^> Uyari: Sanal ortam yok, sistem Python kullanilacak
)

REM ══════════════════════════════════════════════════════════════
REM ADIM 1: GEREKLI MODÜLLER
REM ══════════════════════════════════════════════════════════════
echo.
echo [1/8] Gerekli moduller kontrol ediliyor...

python -c "import PyInstaller" 2>nul
if errorlevel 1 (
    echo   ^> PyInstaller bulunamadi, yukleniyor...
    pip install pyinstaller
) else (
    echo   ^> PyInstaller OK
)

python -c "import PIL" 2>nul
if errorlevel 1 (
    echo   ^> Pillow bulunamadi, yukleniyor...
    pip install Pillow
) else (
    echo   ^> Pillow OK
)

REM ══════════════════════════════════════════════════════════════
REM ADIM 2: ICON OLUŞTURMA
REM ══════════════════════════════════════════════════════════════
echo.
echo [2/8] Icon dosyasi olusturuluyor...

if not exist "icon.ico" (
    python create_icon.py
    if errorlevel 1 (
        echo   ^> UYARI: Icon olusturulamadi!
        echo   ^> Devam etmek icin Enter'a basin veya Ctrl+C ile cikis yapin
        pause
    ) else (
        echo   ^> Icon basariyla olusturuldu: icon.ico
    )
) else (
    echo   ^> Icon zaten mevcut: icon.ico
)

REM ══════════════════════════════════════════════════════════════
REM ADIM 3: ESKİ BUILD DOSYALARINI TEMİZLE
REM ══════════════════════════════════════════════════════════════
echo.
echo [3/8] Eski build dosyalari temizleniyor...

if exist "build" (
    rmdir /s /q build
    echo   ^> build klasoru silindi
)
if exist "dist" (
    rmdir /s /q dist
    echo   ^> dist klasoru silindi
)
if exist "installer_output" (
    rmdir /s /q installer_output
    echo   ^> installer_output klasoru silindi
)

REM ══════════════════════════════════════════════════════════════
REM ADIM 4: PYINSTALLER BUILD
REM ══════════════════════════════════════════════════════════════
echo.
echo [4/8] PyInstaller ile .exe olusturuluyor...
echo   ^> Bu islem 5-15 dakika surebilir...
echo.

python -m PyInstaller --clean CutOptPro.spec

if errorlevel 1 (
    echo.
    echo   ^> HATA: PyInstaller build basarisiz!
    echo   ^> Loglara bakin: build\CutOptPro\warn-CutOptPro.txt
    pause
    exit /b 1
)

echo.
echo   ^> PyInstaller build tamamlandi: dist\CutOptPro\
echo.

REM ══════════════════════════════════════════════════════════════
REM ADIM 5: BUILD TESTİ
REM ══════════════════════════════════════════════════════════════
echo [5/8] Build test ediliyor...

if not exist "dist\CutOptPro\CutOptPro.exe" (
    echo   ^> HATA: CutOptPro.exe bulunamadi!
    pause
    exit /b 1
)

echo   ^> CutOptPro.exe OK
echo.
echo   Test etmek ister misiniz? (E/H)
set /p test_choice="> "

if /i "%test_choice%"=="E" (
    echo   ^> Program test icin aciliyor...
    start "" "dist\CutOptPro\CutOptPro.exe"
    echo   ^> Programi test edin ve kapatın, sonra Enter'a basin
    pause
)

REM ══════════════════════════════════════════════════════════════
REM ADIM 6: INNO SETUP KURULUM DOSYASI
REM ══════════════════════════════════════════════════════════════
echo.
echo [6/8] Inno Setup kurulum dosyasi olusturuluyor...

set INNO_PATH=C:\Users\elekc\AppData\Local\Programs\Inno Setup 6\ISCC.exe

if exist "%INNO_PATH%" (
    echo   ^> Inno Setup bulundu, kurulum dosyasi olusturuluyor...
    "%INNO_PATH%" setup_script.iss

    if errorlevel 1 (
        echo   ^> UYARI: Inno Setup basarisiz!
        echo   ^> Manuel olarak setup_script.iss dosyasini derleyin
    ) else (
        echo   ^> Kurulum dosyasi olusturuldu!
        if exist "installer_output\CutOptPro_v2.0.3_Setup.exe" (
            echo   ^> Dosya: installer_output\CutOptPro_v2.0.3_Setup.exe
        )
    )
) else (
    echo   ^> UYARI: Inno Setup bulunamadi!
    echo   ^> Manuel kurulum: https://jrsoftware.org/isdl.php
    echo   ^> Kurun ve setup_script.iss dosyasini derleyin
)

REM ══════════════════════════════════════════════════════════════
REM ADIM 7: RELEASE KLASÖRÜ OLUŞTUR
REM ══════════════════════════════════════════════════════════════
echo.
echo [7/8] RELEASE klasoru hazirlaniyor...

if not exist "RELEASE" mkdir RELEASE

REM Setup dosyasını kopyala
if exist "installer_output\CutOptPro_v2.0.3_Setup.exe" (
    copy /y "installer_output\CutOptPro_v2.0.3_Setup.exe" "RELEASE\"
    echo   ^> Setup dosyasi kopyalandi
) else (
    echo   ^> UYARI: Setup dosyasi bulunamadi, atlanıyor
)

REM Dokümantasyon kopyala
if exist "LICENSE.txt" (
    copy /y "LICENSE.txt" "RELEASE\"
    echo   ^> LICENSE.txt kopyalandi
)

REM RELEASE README'lerini kontrol et (zaten oluşturduk)
if exist "RELEASE\1_ONCELIKLE_OKU.txt" (
    echo   ^> 1_ONCELIKLE_OKU.txt mevcut
) else (
    echo   ^> UYARI: 1_ONCELIKLE_OKU.txt bulunamadi!
)

if exist "RELEASE\README.txt" (
    echo   ^> README.txt mevcut
) else (
    echo   ^> UYARI: README.txt bulunamadi!
)

REM Portable versiyonu ekle (opsiyonel)
echo.
echo   Portable versiyon (dist klasoru) eklensin mi? (E/H)
set /p portable_choice="> "

if /i "%portable_choice%"=="E" (
    echo   ^> dist klasoru RELEASE'e kopyalaniyor...
    xcopy /e /i /y "dist\CutOptPro" "RELEASE\dist\CutOptPro"
    echo   ^> Portable versiyon eklendi: RELEASE\dist\
)

REM ══════════════════════════════════════════════════════════════
REM ADIM 8: ÖZET VE SONUÇ
REM ══════════════════════════════════════════════════════════════
echo.
echo [8/8] Build tamamlandi!
echo.
echo ════════════════════════════════════════════════════════════════
echo   RELEASE BUILD TAMAMLANDI!
echo ════════════════════════════════════════════════════════════════
echo.
echo   RELEASE klasorunde bulunan dosyalar:
echo.

dir /b RELEASE

echo.
echo ────────────────────────────────────────────────────────────────
echo   SON KULLANICIYA GÖNDERECEKSINIZ DOSYALAR:
echo ────────────────────────────────────────────────────────────────
echo.
echo   [1] CutOptPro_v2.0_Setup.exe    - Kurulum dosyasi (ANA DOSYA)
echo   [2] 1_ONCELIKLE_OKU.txt          - Hizli baslangic
echo   [3] README.txt                   - Detayli kullanim kilavuzu
echo   [4] LICENSE.txt                  - Lisans sozlesmesi
echo.

if exist "RELEASE\dist" (
    echo   [5] dist klasoru                 - Portable versiyon (opsiyonel)
    echo.
)

echo ────────────────────────────────────────────────────────────────
echo   KULLANICIYA SÖYLEYECEKLERİNİZ:
echo ────────────────────────────────────────────────────────────────
echo.
echo   "CutOptPro_v2.0_Setup.exe dosyasini calistirin"
echo   "Kurulum sihirbazini takip edin"
echo   "30 gun ucretsiz deneme (Trial) ile baslayin"
echo   "1_ONCELIKLE_OKU.txt dosyasinda hizli baslangic var"
echo.
echo ════════════════════════════════════════════════════════════════
echo.

REM RELEASE klasörünü aç
if exist "RELEASE" (
    echo RELEASE klasoru aciliyor...
    start "" "RELEASE"
)

echo.
echo Build sureci tamamlandi!
echo RELEASE klasorunu ZIP'leyip dagitabilirsiniz.
echo.

pause
