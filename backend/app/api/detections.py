from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.enums import Severity
from app.schemas.detection import DetectionEventOut
from app.services import queries

router = APIRouter(prefix="/api/detections", tags=["detections"])


@router.get("", response_model=list[DetectionEventOut])
def list_detections(
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    severity: Severity | None = None,
    db: Session = Depends(get_db),
):
    return queries.list_detections(db, limit=limit, offset=offset, severity=severity)


@router.get("/{detection_id}", response_model=DetectionEventOut)
def get_detection(detection_id: int, db: Session = Depends(get_db)):
    detection = queries.get_detection(db, detection_id)
    if detection is None:
        raise HTTPException(status_code=404, detail="Detection not found")
    return detection
