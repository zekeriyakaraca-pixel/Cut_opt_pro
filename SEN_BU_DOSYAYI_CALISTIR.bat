@echo off
REM ════════════════════════════════════════════════════════════════
REM CutOpt Pro - TEK TIKLA SETUP HAZIRLA
REM ════════════════════════════════════════════════════════════════

color 0B
title CutOpt Pro - Setup Hazirlayici

cls
echo.
echo ════════════════════════════════════════════════════════════════
echo.
echo       CutOpt Pro v2.0 - SETUP DOSYASI HAZIRLAYICI
echo.
echo ════════════════════════════════════════════════════════════════
echo.
echo   Bu script OTOMATIK olarak:
echo.
echo   [*] Icon olusturacak
echo   [*] Projeyi .exe'ye donusturecek
echo   [*] Kurulum dosyasi olusturacak
echo   [*] RELEASE klasorune toplayacak
echo.
echo   Sonucta "RELEASE" klasorunde SON KULLANICIYA
echo   gonderilecek dosyalari bulacaksiniz!
echo.
echo ════════════════════════════════════════════════════════════════
echo.
echo   Devam etmek icin bir tusa basin...
echo.

pause

REM Ana build script'i çalıştır
call RELEASE_BUILD.bat

REM Build tamamlandı mesajı
cls
echo.
echo ════════════════════════════════════════════════════════════════
echo.
echo   ✓ SETUP DOSYASI HAZIR!
echo.
echo ════════════════════════════════════════════════════════════════
echo.
echo   RELEASE klasorunde bulunan dosyalari
echo   SON KULLANICIYA gonderebilirsiniz:
echo.
echo   [1] CutOptPro_v2.0_Setup.exe    - Ana kurulum dosyasi
echo   [2] 1_ONCELIKLE_OKU.txt          - Hizli baslangic
echo   [3] README.txt                   - Detayli kilavuz
echo   [4] LICENSE.txt                  - Lisans sozlesmesi
echo   [5] DAGITIM_KILAVUZU.txt         - Nasil dagitilacagi
echo.
echo ────────────────────────────────────────────────────────────────
echo.
echo   Musteriye soyleyin:
echo   "CutOptPro_v2.0_Setup.exe dosyasini calistir"
echo.
echo ════════════════════════════════════════════════════════════════
echo.

REM RELEASE klasörünü aç
if exist "RELEASE" (
    start "" "RELEASE"
)

echo RELEASE klasoru acildi.
echo.
echo Dosyalari ZIP'leyip gonderebilirsiniz!
echo.

pause
