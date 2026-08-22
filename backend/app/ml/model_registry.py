"""Loads a pinned, already-trained model version from ml/models/.

Training and inference are separate processes (spec section 11): this
module never trains, it only loads what ml/training/*.py already produced
and committed to disk. If the pinned version's files are missing, that's a
deployment error and should fail loudly rather than silently retraining or
falling back to an untrained model.
"""

import json
import logging
from functools import lru_cache
from pathlib import Path

import joblib

from app.core.config import settings

logger = logging.getLogger(__name__)


class LoadedModel:
    def __init__(self, model, metadata: dict):
        self.model = model
        self.metadata = metadata

    @property
    def name(self) -> str:
        return self.metadata["model_name"]

    @property
    def version(self) -> str:
        return self.metadata["version"]

    @property
    def feature_list(self) -> list[str]:
        return self.metadata["feature_list"]


def _load(model_name: str, version: str) -> LoadedModel:
    models_dir = Path(settings.ml_models_dir)
    model_file = models_dir / f"{model_name}_v{version}.joblib"
    metadata_file = models_dir / f"{model_name}_v{version}.json"

    if not model_file.exists() or not metadata_file.exists():
        raise FileNotFoundError(
            f"Model '{model_name}' version '{version}' not found in {models_dir}. "
            f"Run the corresponding training script in ml/training/ first."
        )

    metadata = json.loads(metadata_file.read_text())
    model = joblib.load(model_file)
    logger.info("Loaded model %s v%s from %s", model_name, version, model_file)
    return LoadedModel(model=model, metadata=metadata)


@lru_cache(maxsize=None)
def get_random_forest() -> LoadedModel:
    return _load("random_forest", settings.random_forest_version)


@lru_cache(maxsize=None)
def get_isolation_forest() -> LoadedModel:
    return _load("isolation_forest", settings.isolation_forest_version)
