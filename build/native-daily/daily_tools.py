"""Select the project-local toolchain for desktop builds and module repair."""
from pathlib import Path
import os
import shutil

TOOLS = Path(__file__).resolve().parents[2] / "tools"


def ffdec_dir():
    folder = TOOLS / "ffdec"
    if not (folder / "ffdec.jar").is_file() or not (folder / "lib").is_dir():
        raise ValueError(f"Missing local FFDec (ffdec.jar and lib/): {folder}")
    return folder


def java_bin():
    # New local environments must never fall through to an unrelated SDK.
    if (TOOLS / "jdk").exists() or (TOOLS / "environment.sha256.json").exists():
        return TOOLS / "jdk/bin"
    if os.environ.get("JAVA_HOME"):
        return Path(os.environ["JAVA_HOME"]) / "bin"
    executable = os.environ.get("FLASHLITE_JAVA") or shutil.which("javac")
    if not executable:
        raise RuntimeError("Java JDK missing. Install tools/jdk or set JAVA_HOME.")
    return Path(executable).resolve().parent
