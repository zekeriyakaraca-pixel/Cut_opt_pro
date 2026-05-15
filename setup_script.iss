; ============================================
; CutOpt Pro - Inno Setup Script
; ============================================
; Profesyonel Windows Installer oluşturur
;
; Gereksinimler:
;   - Inno Setup 6.x (https://jrsoftware.org/isinfo.php)
;   - PyInstaller ile oluşturulmuş dist\CutOptPro klasörü
;
; Kullanım:
;   1. build_exe.bat ile projeyi build edin
;   2. Bu dosyayı Inno Setup Compiler ile derleyin
;   veya komut satırından:
;      "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" setup_script.iss
; ============================================

#define MyAppName "CutOpt Pro"
#define MyAppVersion "2.0.3"
#define MyAppPublisher "CutOpt Solutions"
#define MyAppURL "https://www.cutoptpro.com"
#define MyAppExeName "CutOptPro.exe"

[Setup]
; Temel Bilgiler
AppId={{A7B9C3D4-E5F6-47A8-B9C0-D1E2F3A4B5C6}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}

; Kurulum Ayarları
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
LicenseFile=LICENSE.txt
OutputDir=installer_output
OutputBaseFilename=CutOptPro_v{#MyAppVersion}_Setup
SetupIconFile=icon.ico
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern

; Ayrıcalıklar (Normal kullanıcı için)
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog

; Yükleme Bilgileri
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName}

; Windows Sürüm Gereksinimleri
MinVersion=6.1sp1
ArchitecturesInstallIn64BitMode=x64

[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "quicklaunchicon"; Description: "{cm:CreateQuickLaunchIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked; OnlyBelowVersion: 6.1; Check: not IsAdminInstallMode

[Files]
; Ana uygulama dosyaları
Source: "dist\CutOptPro\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
; İkon dosyası (kısayollar için)
Source: "icon.ico"; DestDir: "{app}"; Flags: ignoreversion
; README ve dokümantasyon
Source: "README_SETUP.md"; DestDir: "{app}"; DestName: "README.txt"; Flags: ignoreversion isreadme

[Icons]
; Başlat menüsü kısayolu
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\icon.ico"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
; Masaüstü kısayolu (opsiyonel)
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon; IconFilename: "{app}\icon.ico"
; Hızlı başlat (eski Windows sürümleri)
Name: "{userappdata}\Microsoft\Internet Explorer\Quick Launch\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: quicklaunchicon; IconFilename: "{app}\icon.ico"

[Run]
; Kurulumdan sonra uygulamayı çalıştır (opsiyonel)
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[Code]
{ Pascal Script - Özel Kurulum Mantığı }

function InitializeUninstall(): Boolean;
var
  Response: Integer;
begin
  Result := True;
  Response := MsgBox('CutOpt Pro kaldırılacak.' + #13#10#13#10 +
                     'Proje dosyalarınız ve ayarlarınız korunacaktır.' + #13#10 +
                     'Manuel olarak silmek isterseniz şu konuma bakın:' + #13#10 +
                     ExpandConstant('{userappdata}\CutOptPro') + #13#10#13#10 +
                     'Devam etmek istiyor musunuz?',
                     mbConfirmation, MB_YESNO);

  if Response = IDNO then
    Result := False;
end;

[Messages]
; Özel mesajlar (Türkçe)
turkish.WelcomeLabel2=Bu sihirbaz [name/ver] uygulamasını bilgisayarınıza kuracaktır.%n%nCutOpt Pro, profesyonel malzeme kesim optimizasyonu için geliştirilmiş tam özellikli bir çözümdür.%n%nDevam etmeden önce diğer tüm uygulamaları kapatmanız önerilir.
english.WelcomeLabel2=This will install [name/ver] on your computer.%n%nCutOpt Pro is a fully-featured solution for professional material cutting optimization.%n%nIt is recommended that you close all other applications before continuing.
