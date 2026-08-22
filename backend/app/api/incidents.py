from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.websocket import manager
from app.database.session import get_db
from app.models.enums import IncidentStatus
from app.schemas.incident import IncidentDetailOut, IncidentOut, IncidentStatusUpdate
from app.services import queries
from app.services.incident_management import InvalidStatusTransition, update_status

router = APIRouter(prefix="/api/incidents", tags=["incidents"])


@router.get("", response_model=list[IncidentOut])
def list_incidents(
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    status: IncidentStatus | None = None,
    db: Session = Depends(get_db),
):
    return queries.list_incidents(db, limit=limit, offset=offset, status=status)


@router.get("/{incident_id}", response_model=IncidentDetailOut)
def get_incident(incident_id: int, db: Session = Depends(get_db)):
    incident = queries.get_incident(db, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")

    return IncidentDetailOut(
        **IncidentOut.model_validate(incident).model_dump(),
        created_at=incident.created_at,
        updated_at=incident.updated_at,
        evidence=queries.get_incident_evidence(db, incident_id),
        timeline=queries.build_incident_timeline(db, incident),
        detection_methods=queries.get_incident_detection_methods(db, incident),
    )


@router.patch("/{incident_id}", response_model=IncidentOut)
async def patch_incident_status(
    incident_id: int, body: IncidentStatusUpdate, db: Session = Depends(get_db)
):
    incident = queries.get_incident(db, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")

    try:
        updated = update_status(db, incident, body.status)
    except InvalidStatusTransition as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    await manager.broadcast(
        "incident.status_updated",
        {"id": updated.id, "incident_number": updated.incident_number, "status": updated.status.value},
    )
    return updated
