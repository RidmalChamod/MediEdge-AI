"""Check which Phase 0 tools and packages are installed.

Usage: python scripts/check_env.py
"""
import importlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _bootstrap  # noqa: E402,F401

PACKAGES = ["osmnx", "geopandas", "networkx", "pandas", "numpy", "sklearn",
            "matplotlib", "requests", "dotenv", "traci", "sumolib"]
COMMANDS = {
    "git": ["git", "--version"],
    "sumo": ["sumo", "--version"],
    "netconvert": ["netconvert", "--version"],
    "opp_run (OMNeT++)": ["opp_run", "-v"],
}


def first_line(cmd: list) -> str:
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        text = (out.stdout or out.stderr).strip().splitlines()
        return text[0] if text else "(no output)"
    except Exception as e:  # noqa: BLE001
        return f"error: {e}"


def main() -> None:
    ok = True
    print(f"Python {sys.version.split()[0]}  ({sys.executable})\n")

    print("Python packages")
    for name in PACKAGES:
        try:
            mod = importlib.import_module(name)
            print(f"  [ok]      {name:12s} {getattr(mod, '__version__', '')}")
        except ImportError:
            ok = False
            print(f"  [missing] {name}")

    print("\nCommand-line tools")
    for label, cmd in COMMANDS.items():
        if shutil.which(cmd[0]):
            print(f"  [ok]      {label:20s} {first_line(cmd)}")
        else:
            ok = False
            print(f"  [missing] {label}")

    print("\nEnvironment")
    sumo_home = os.environ.get("SUMO_HOME")
    print(f"  SUMO_HOME = {sumo_home or '(not set)'}")
    ok &= bool(sumo_home)

    print("\nNote: if OMNeT++ is installed in WSL, run this script inside WSL to detect it.")
    print("\nAll good." if ok else "\nSome items missing: see docs/setup.md.")


if __name__ == "__main__":
    main()
