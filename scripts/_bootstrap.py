"""Make `import mediedge` work when running scripts directly (python scripts/...)."""
import os
import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parents[1] / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

# If SUMO_HOME is not set, use SUMO installed by pip (eclipse-sumo, see requirements.txt).
# An existing SUMO_HOME (e.g. /usr/share/sumo in WSL) is never changed.
if not os.environ.get("SUMO_HOME"):
    try:
        import sumo  # the eclipse-sumo package
        os.environ["SUMO_HOME"] = sumo.SUMO_HOME
        os.environ["PATH"] = str(Path(sumo.SUMO_HOME) / "bin") + os.pathsep + os.environ["PATH"]
    except ImportError:
        pass  # no pip SUMO: the script will say "SUMO not found"
