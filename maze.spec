from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs

app = Analysis(
    ["main.py"],
    binaries=collect_dynamic_libs("mediapipe") + collect_dynamic_libs("onnxruntime"),
    datas=[
        ("data/levels", "data/levels"),
        ("assets", "assets"),
        ("models", "models"),
        ("maze.ico", "."),
    ] + collect_data_files("sv_ttk"),
)

exe = EXE(
    PYZ(app.pure),
    app.scripts,
    app.binaries,
    app.datas,
    [],
    name="迷宫探险",
    icon="maze.ico",
    console=False,
    upx=False,
)
