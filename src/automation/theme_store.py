"""Shared appearance preference, unrelated to the actively viewed account."""
import os
from pathlib import Path
import tempfile

THEMES = ("leaf", "simple", "classic")
NAMES = {"leaf": "木叶手记", "simple": "简约白", "classic": "原游戏风格"}


def _path():
    folder = os.environ.get("LOCALAPPDATA")
    if folder and Path(folder).is_absolute():
        return Path(folder) / "FlashLite64Trial" / "ui-theme.txt"
    return None


def read_theme():
    path = _path()
    if path is None:
        return THEMES[0]
    try:
        with path.open("rb") as f:
            key = f.read(16).removesuffix(b"\n").removesuffix(b"\r").decode("ascii")
        return key if key in THEMES else THEMES[0]
    except (OSError, UnicodeError):
        return THEMES[0]


def write_theme(name):
    path = _path()
    if path is None or name not in THEMES:
        return False
    tmp = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix="theme-", delete=False) as f:
            tmp = Path(f.name)
            f.write(name.encode("ascii"))
        os.replace(tmp, path)
        return True
    except OSError:
        return False
    finally:
        if tmp is not None:
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass
