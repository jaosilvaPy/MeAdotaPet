from pathlib import Path


base_dir = Path(SPECPATH)
repo_root = base_dir.parent

datas = [
    (str(base_dir / "meadotapet-logo.png"), "."),
    (str(base_dir / "meadotapet.ico"), "."),
    (str(base_dir / "abrace-ong.png"), "."),
    # Mapa ONG -> banco Supabase (multi-database). Um config/ongs_config.json
    # ao lado do .exe tem prioridade sobre esta cópia empacotada.
    (str(base_dir / "config" / "ongs_config.json"), "config"),
]
for env_candidate in (base_dir / ".env", repo_root / ".env"):
    if env_candidate.is_file():
        datas.append((str(env_candidate), "."))
        break

a = Analysis(
    [str(base_dir / "app.py")],
    pathex=[str(base_dir)],
    binaries=[],
    datas=datas,
    hiddenimports=[
        "supabase",
        "gotrue",
        "postgrest",
        "realtime",
        "storage3",
        "supafunc",
        "httpx",
        "dotenv",
    ],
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
    name="MeAdotaPet",
    icon=str(base_dir / "meadotapet.ico"),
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
)
