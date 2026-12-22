# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for Chashm on Windows.

Build from the repository root:

    pyinstaller --noconfirm --clean packaging/windows/chashm.spec

The spec is also used by .github/workflows/release.yml.
"""
from pathlib import Path

# SPECPATH is provided by PyInstaller and points at the directory containing
# this spec file. Walk up until the repository root is found so the spec also
# works if PyInstaller reports a file path instead.
ROOT = Path(SPECPATH).resolve()  # noqa: F821 - SPECPATH is set by PyInstaller
if ROOT.is_file():
    ROOT = ROOT.parent
while not (ROOT / "overlay.py").is_file() and ROOT != ROOT.parent:
    ROOT = ROOT.parent

a = Analysis(
    [str(ROOT / "overlay.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=[],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "unittest", "pytest"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="Chashm",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ROOT / "assets" / "chashm.ico"),
    version=str(ROOT / "packaging" / "windows" / "version_info.txt"),
)
