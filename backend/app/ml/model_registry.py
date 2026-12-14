"""Load/save model artifacts and metadata."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib

from app.ml.config import artifacts_dir


@dataclass
class ModelArtifact:
    artifact_id: str
    model: Any
    feature_columns: list[str]
    metadata: dict[str, Any]
    path: Path


def artifact_paths(artifact_id: str) -> tuple[Path, Path, Path]:
    base = artifacts_dir() / artifact_id
    base.mkdir(parents=True, exist_ok=True)
    return base / "model.joblib", base / "metadata.json", base / "evaluation.json"


def save_artifact(
    *,
    artifact_id: str,
    model: Any,
    feature_columns: list[str],
    metadata: dict[str, Any],
    evaluation: dict[str, Any] | None = None,
) -> Path:
    model_path, meta_path, eval_path = artifact_paths(artifact_id)
    joblib.dump({"model": model, "feature_columns": feature_columns}, model_path)
    payload = {**metadata, "artifact_id": artifact_id, "feature_columns": feature_columns}
    meta_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    if evaluation is not None:
        eval_path.write_text(json.dumps(evaluation, indent=2), encoding="utf-8")
    return model_path.parent


def load_artifact(artifact_id: str) -> ModelArtifact:
    model_path, meta_path, _ = artifact_paths(artifact_id)
    if not model_path.exists() or not meta_path.exists():
        raise FileNotFoundError(f"Model artifact not found: {artifact_id} ({model_path})")
    blob = joblib.load(model_path)
    metadata = json.loads(meta_path.read_text(encoding="utf-8"))
    return ModelArtifact(
        artifact_id=artifact_id,
        model=blob["model"],
        feature_columns=list(blob["feature_columns"]),
        metadata=metadata,
        path=model_path.parent,
    )


def load_evaluation(artifact_id: str) -> dict[str, Any] | None:
    _, _, eval_path = artifact_paths(artifact_id)
    if not eval_path.exists():
        return None
    return json.loads(eval_path.read_text(encoding="utf-8"))


def list_artifacts() -> list[dict[str, Any]]:
    root = artifacts_dir()
    items: list[dict[str, Any]] = []
    for child in sorted(root.iterdir()):
        meta = child / "metadata.json"
        if child.is_dir() and meta.exists():
            items.append(json.loads(meta.read_text(encoding="utf-8")))
    return items


def artifact_exists(artifact_id: str) -> bool:
    model_path, meta_path, _ = artifact_paths(artifact_id)
    return model_path.exists() and meta_path.exists()
