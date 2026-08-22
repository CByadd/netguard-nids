from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.api.websocket import manager
from app.database.session import get_db
from app.schemas.incident import IncidentOut
from app.services.detection_pipeline import process_window
from app.services.simulator import SCENARIOS, generate_scenario

router = APIRouter(prefix="/api/simulator", tags=["simulator"])


@router.get("/scenarios")
def list_scenarios() -> list[str]:
    return sorted(SCENARIOS)


@router.post("/run/{scenario}", response_model=IncidentOut | None)
async def run_scenario(scenario: str, db: Session = Depends(get_db)):
    if scenario not in SCENARIOS:
        raise HTTPException(
            status_code=404, detail=f"Unknown scenario. Supported: {sorted(SCENARIOS)}"
        )

    source_ip, flows = generate_scenario(scenario)
    observed_at = datetime.now(timezone.utc)

    # process_window does synchronous DB work — run off the event loop so a
    # slow run doesn't stall other clients' WebSocket connections.
    incident = await run_in_threadpool(
        process_window, db, source_ip, flows, window_seconds=2.0, observed_at=observed_at
    )

    if incident is not None:
        # create_incident sets first_seen to the exact `observed_at` passed
        # in; an incident this call only correlated into (rather than
        # created) will have an earlier first_seen. Distinguishes "New
        # incident" from "existing incident updated" without needing
        # process_window to change its return shape.
        event_type = "incident.new" if incident.first_seen == observed_at else "incident.updated"
        await manager.broadcast(
            event_type,
            {
                "id": incident.id,
                "incident_number": incident.incident_number,
                "title": incident.title,
                "severity": incident.severity.value,
                "risk_score": incident.risk_score,
                "source": incident.source,
                "target": incident.target,
            },
        )
    else:
        await manager.broadcast("traffic.normal", {"source_ip": source_ip, "scenario": scenario})

    return incident
