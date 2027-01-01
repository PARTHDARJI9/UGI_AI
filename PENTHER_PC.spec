# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['ui/penther_pc_app.py'],
    pathex=[],
    binaries=[],
    datas=[('assets', 'assets'), ('ui/penther_pc', 'ui/penther_pc'), ('penther_ui', 'penther_ui')],
    hiddenimports=['PySide6.QtWebEngineWidgets', 'PySide6.QtWebEngineCore', 'PySide6.QtWebChannel', 'uiautomation'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['torch', 'torchvision', 'transformers', 'scipy', 'sklearn', 'sympy', 'matplotlib', 'pandas', 'onnxruntime'],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='PENTHER_PC',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['assets/penther_logo.ico'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='PENTHER_PC',
)
