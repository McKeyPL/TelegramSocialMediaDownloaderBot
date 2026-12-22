"""Install Python dependencies when their requirements have changed."""

import hashlib
import os
import subprocess
import sys
from pathlib import Path
from uuid import uuid4


def prepare_venv(root):
    if sys.version_info < (3, 12):
        sys.exit("Install Python 3.12 or newer before upgrading the bot.")
    env = root / ".venv"
    python = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    backup = None
    if env.exists():
        if not (env / "pyvenv.cfg").is_file() or env.is_symlink() or env.is_junction():
            sys.exit("Expected a local Python virtual environment in .venv.")
        backup = root / ".venv.previous"
        if backup.exists():
            sys.exit("Move .venv.previous before migrating another environment.")
        env.rename(backup)
    try:
        subprocess.run([sys.executable, "-m", "venv", env], check=True)
        subprocess.run([python, Path(__file__).resolve()], check=True)
    except (OSError, subprocess.CalledProcessError):
        if env.exists():
            env.rename(root / f".venv.failed-{uuid4().hex}")
        if backup is not None:
            backup.rename(env)
        raise


def main():
    requirements = Path(__file__).resolve().parents[1] / "requirements.txt"
    digest = hashlib.sha256(requirements.read_bytes()).hexdigest()
    marker = Path(sys.prefix) / ".telegram-downloader-requirements"
    pip_available = subprocess.run(
        [sys.executable, "-m", "pip", "--version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    ).returncode == 0
    if not pip_available:
        subprocess.run([sys.executable, "-m", "ensurepip", "--upgrade"], check=True)
    if pip_available and marker.is_file() and marker.read_text(encoding="ascii").strip() == digest:
        return
    subprocess.run([sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "-r", str(requirements)], check=True)
    subprocess.run([sys.executable, "-m", "pip", "check"], check=True)
    marker.write_text(digest + "\n", encoding="ascii")


if __name__ == "__main__":
    if sys.argv[1:] == ["--prepare"]:
        prepare_venv(Path(__file__).resolve().parents[1])
    else:
        main()
