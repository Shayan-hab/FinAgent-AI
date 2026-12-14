"""ML prediction and model metadata endpoints."""

from fastapi import APIRouter, HTTPException, status

from app.core.config import get_settings
from app.core.deps import RequireAdmin, RequireAnalystPlus
from app.ml.model_registry import artifact_exists, list_artifacts, load_artifact, load_evaluation
from app.ml.predict import ModelNotAvailableError, predict_ops
from app.schemas.ml import BatchPredictRequest, PredictRequest, PredictResponse

router = APIRouter()


@router.post("/predict", response_model=PredictResponse)
def predict(body: PredictRequest, _: RequireAnalystPlus) -> PredictResponse:
    try:
        result = predict_ops(body.model_dump())
    except ModelNotAvailableError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    return PredictResponse(**result)


@router.post("/batch-predict")
def batch_predict(body: BatchPredictRequest, _: RequireAdmin) -> dict:
    results = []
    errors = []
    for idx, item in enumerate(body.items):
        try:
            results.append(predict_ops(item.model_dump()))
        except ModelNotAvailableError as exc:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
        except Exception as exc:  # noqa: BLE001
            errors.append({"index": idx, "error": str(exc)})
    return {"items": results, "errors": errors}


@router.get("/model-info")
def model_info(_: RequireAnalystPlus) -> dict:
    settings = get_settings()
    artifact_id = settings.ml_default_artifact
    if not artifact_exists(artifact_id):
        return {
            "loaded": False,
            "configured_artifact": artifact_id,
            "model_family": settings.ml_primary_model,
            "bank_id": settings.ml_bank_id,
            "default_currency": settings.default_currency,
            "available_artifacts": list_artifacts(),
            "note": "Train with: python -m scripts.train_pk_ops",
        }
    artifact = load_artifact(artifact_id)
    return {
        "loaded": True,
        "configured_artifact": artifact_id,
        "model_family": settings.ml_primary_model,
        "bank_id": settings.ml_bank_id,
        "default_currency": settings.default_currency,
        "metadata": artifact.metadata,
        "available_artifacts": list_artifacts(),
    }


@router.get("/evaluation")
def evaluation(_: RequireAnalystPlus) -> dict:
    settings = get_settings()
    evaluation_payload = load_evaluation(settings.ml_default_artifact)
    if evaluation_payload is None:
        return {
            "available": False,
            "reason": f"evaluation.json not found for {settings.ml_default_artifact}",
            "available_artifacts": list_artifacts(),
        }
    return {"available": True, "artifact_id": settings.ml_default_artifact, "evaluation": evaluation_payload}


@router.get("/models")
def models(_: RequireAnalystPlus) -> dict:
    return {"items": list_artifacts()}
