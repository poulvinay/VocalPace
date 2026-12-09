# -*- mode: python ; coding: utf-8 -*-

import sys

from PyInstaller.utils.hooks import collect_data_files

piper_data = collect_data_files('piper_tts')

a = Analysis(
    ['app.py'],
    pathex=[],
    binaries=[],
    datas=piper_data,
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='VocalPace',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['icon/VocalPace.png'],
)

if sys.platform == 'darwin':
    app = BUNDLE(
        exe,
        name='VocalPace.app',
        icon='icon/VocalPace.png',
        bundle_identifier='local.vocalpace.app',
    )
