from pathlib import Path
import subprocess
import sys

if __name__ == "__main__":
    # 本机从 PyCharm 或系统 Python 直接运行时，共用已配置的体感环境。
    entry = Path(__file__).resolve()    #    获取 main.py 自身的绝对路径，供后面的代码定位 Python 解释器，并在需要时用它重新运行 main.py
    for candidate in (
        entry.parent.parent / ".maze-venv" / "Scripts" / "python.exe",
        entry.parent.parent.parent / ".maze-venv" / "Scripts" / "python.exe",
    ):
        if candidate.is_file():
            if candidate != Path(sys.executable):
                sys.exit(subprocess.call([str(candidate), str(entry), *sys.argv[1:]]))
            break

    from ui import create_window
    create_window()

