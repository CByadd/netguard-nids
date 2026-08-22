from fastapi import APIRouter

from app.detection.engine import DEFAULT_RULES
from app.schemas.rule_info import RuleInfoOut

router = APIRouter(prefix="/api/rules", tags=["rules"])


@router.get("", response_model=list[RuleInfoOut])
def list_rules():
    return [
        RuleInfoOut(
            rule_id=rule.rule_id,
            name=rule.name,
            description=rule.description,
            category=rule.category,
            severity=rule.severity,
            parameters=vars(rule),
        )
        for rule in DEFAULT_RULES
    ]
