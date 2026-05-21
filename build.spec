# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

import sys, os
from PyInstaller.utils.hooks import collect_submodules

# Gather all PyQt5 plugins automatically
hiddenimports = collect_submodules('PyQt5')

# Add your data files here (db, images, etc.)
datas = [
    ('students.db', '.'),      # bundle students.db
    ('logo.jpg', '.'),         # logo
    # ('helmet.ico', '.'),     # removed because it doesn't exist
]

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data,
          cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='QRMonitoringSystem',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False  # GUI app, no console
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='QRMonitoringSystem'
)
