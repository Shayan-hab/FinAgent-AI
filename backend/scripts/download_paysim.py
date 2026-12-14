"""Download PaySim from Kaggle into ml/datasets/paysim/ (requires Kaggle credentials)."""

from __future__ import annotations

import logging
import zipfile
from pathlib import Path

from app.ml.config import datasets_dir

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main() -> None:
    target = datasets_dir() / "paysim"
    target.mkdir(parents=True, exist_ok=True)
    try:
        from kaggle.api.kaggle_api_extended import KaggleApi
    except ImportError as exc:
        raise SystemExit("kaggle package not installed") from exc

    api = KaggleApi()
    api.authenticate()
    logger.info("Downloading ealaxi/paysim1 ...")
    api.dataset_download_files("ealaxi/paysim1", path=str(target), unzip=False)
    zips = list(target.glob("*.zip"))
    if not zips:
        raise SystemExit("Download completed but no zip found")
    with zipfile.ZipFile(zips[0], "r") as zf:
        zf.extractall(target)
    logger.info("PaySim extracted to %s", target)
    print(f"PaySim ready under {target}")
    print("Next: python -m scripts.train_paysim")


if __name__ == "__main__":
    main()
