# ML Assets

## Artifacts

| Artifact | Tier | How to train |
|----------|------|--------------|
| `pk_ops_xgb_v1` | C (PK synthetic) | `cd backend && python -m scripts.train_pk_ops` |
| `paysim_xgb_v1` | A (research) | `python -m scripts.download_paysim` then `python -m scripts.train_paysim` |
| `bank_<id>_xgb_v*` | D | When authorized bank data is mapped via `bank_ingest` |

Binaries live under `ml/artifacts/<artifact_id>/` (`model.joblib`, `metadata.json`, `evaluation.json`).

## Important

- Tier C metrics are **synthetic demo metrics**, not Pakistani bank production performance.
- PaySim is international research data — never label it as Pakistan ground truth.
- Swap active model with `ML_DEFAULT_ARTIFACT` in `.env`.
