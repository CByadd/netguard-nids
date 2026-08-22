import json
from pathlib import Path

from fastapi import APIRouter

from app.core.config import settings
from app.schemas.model_info import ModelInfoOut

router = APIRouter(prefix="/api/models", tags=["models"])


@router.get("", response_model=list[ModelInfoOut])
def list_models():
    models_dir = Path(settings.ml_models_dir)
    if not models_dir.exists():
        return []

    active_versions = {
        "random_forest": settings.random_forest_version,
        "isolation_forest": settings.isolation_forest_version,
    }

    results = []
    for metadata_file in sorted(models_dir.glob("*.json")):
        metadata = json.loads(metadata_file.read_text())
        results.append(
            ModelInfoOut(
                model_name=metadata["model_name"],
                version=metadata["version"],
                training_dataset=metadata["training_dataset"],
                training_date=metadata["training_date"],
                feature_list=metadata["feature_list"],
                evaluation_metrics=metadata["evaluation_metrics"],
                is_active=active_versions.get(metadata["model_name"]) == metadata["version"],
            )
        )
    return results
