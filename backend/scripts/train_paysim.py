"""Train PaySim research model if CSV is available."""

from __future__ import annotations

import json
import logging

from app.ml.train import train_paysim

logging.basicConfig(level=logging.INFO)


def main() -> None:
    try:
        result = train_paysim()
    except FileNotFoundError as exc:
        raise SystemExit(str(exc)) from exc
    print(json.dumps(result["evaluation"], indent=2))
    print("Saved artifact: paysim_xgb_v1")


if __name__ == "__main__":
    main()
