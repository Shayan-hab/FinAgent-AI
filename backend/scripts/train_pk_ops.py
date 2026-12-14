"""Train the default Pakistan ops XGBoost model (Tier C)."""

from __future__ import annotations

import json
import logging

from app.ml.predict import clear_model_cache
from app.ml.train import train_pk_ops

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main() -> None:
    result = train_pk_ops()
    clear_model_cache()
    print(json.dumps(result["evaluation"], indent=2))
    print("Saved artifact: pk_ops_xgb_v1")


if __name__ == "__main__":
    main()
