from pydantic import BaseModel, ConfigDict


class ModelInfoOut(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    model_name: str
    version: str
    training_dataset: str
    training_date: str
    feature_list: list[str]
    evaluation_metrics: dict
    is_active: bool
