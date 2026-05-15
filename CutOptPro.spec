# -*- mode: python ; coding: utf-8 -*-
"""
CutOpt Pro - PyInstaller Spec Dosyası
======================================
Bu dosya PyInstaller tarafından kullanılır ve uygulamanın nasıl paketleneceğini tanımlar.

Kullanım:
    pyinstaller CutOptPro.spec
"""

import sys
import os
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

block_cipher = None

# Uygulama verilerini topla
datas = []

# i18n çeviri dosyaları
if os.path.exists('backend/i18n'):
    datas.append(('backend/i18n', 'backend/i18n'))

# Profil veritabanı (zorunlu)
if os.path.exists('profil_database.json'):
    datas.append(('profil_database.json', '.'))

# Boş başlangıç projesi
if os.path.exists('projeler/Proje_1'):
    datas.append(('projeler/Proje_1', 'projeler/Proje_1'))

# Google Drive OAuth credentials (müşteri yapılandırma gerektirmeden Drive kullanabilsin)
if os.path.exists('credentials.json'):
    datas.append(('credentials.json', '.'))

# PySide6 eklentileri
datas += collect_data_files('PySide6')

# Tüm modülleri topla
hiddenimports = [
    'PySide6.QtCore',
    'PySide6.QtGui',
    'PySide6.QtWidgets',
    'PySide6.QtCharts',
    'numpy',
    'pandas',
    'matplotlib',
    'scipy',
    'openpyxl',
    'reportlab',
    'qrcode',
    'PIL',
    'cryptography',
    # Google Drive senkronizasyonu
    'google.auth',
    'google.auth.transport.requests',
    'google.oauth2.credentials',
    'google_auth_oauthlib',
    'google_auth_oauthlib.flow',
    'googleapiclient',
    'googleapiclient.discovery',
    'googleapiclient.http',
]

# Alt modülleri otomatik topla
hiddenimports += collect_submodules('backend')
hiddenimports += collect_submodules('frontend')
hiddenimports += collect_submodules('controllers')
hiddenimports += collect_submodules('reportlab')
hiddenimports += collect_submodules('openpyxl')

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter', 'test', 'tests'],  # Gereksiz modülleri çıkar
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='CutOptPro',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,  # GUI uygulaması - konsol gösterme
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='icon.ico',  # İkon dosyası (opsiyonel)
    version_file='version_info.txt',  # Versiyon bilgisi (opsiyonel)
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='CutOptPro',
)
