from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.traffic import NetworkFlowOut
from app.services import queries

router = APIRouter(prefix="/api/traffic", tags=["traffic"])


@router.get("", response_model=list[NetworkFlowOut])
def list_traffic(
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    source_ip: str | None = None,
    db: Session = Depends(get_db),
):
    return queries.list_flows(db, limit=limit, offset=offset, source_ip=source_ip)
