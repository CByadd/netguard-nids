from pydantic import BaseModel

from app.models.enums import Severity


class RuleInfoOut(BaseModel):
    rule_id: str
    name: str
    description: str
    category: str
    severity: Severity
    parameters: dict
