"""Load simulation parameters and repository paths."""
from functools import lru_cache
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = REPO_ROOT / "config" / "params.yaml"
DATA_RAW = REPO_ROOT / "data" / "raw"
DATA_PROCESSED = REPO_ROOT / "data" / "processed"
SIM_DIR = REPO_ROOT / "sim"


@lru_cache(maxsize=1)
def load_params(path: Path = CONFIG_PATH) -> dict:
    """Return config/params.yaml as a dict (cached)."""
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def study_bbox() -> dict:
    """Study-area bounding box: {'north', 'south', 'east', 'west'} in WGS84 degrees."""
    return load_params()["study_area"]["bbox"]
