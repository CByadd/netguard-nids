# API

FastAPI app: `backend/app/main.py`. Interactive docs at `/docs` when the server is running.

Every route handler is a thin adapter — parse params, call a query/service function, shape the response. Business logic lives in `backend/app/services/` (see `queries.py` for reads, `incident_management.py`/`detection_pipeline.py` for writes).

## REST

| Method | Path | Notes |
|---|---|---|
| GET | `/api/system/health` | Real DB connectivity check, not a static "ok" |
| GET | `/api/dashboard/summary` | Active devices, open/critical incidents, recent detections, threat distribution |
| GET | `/api/traffic` | `limit`, `offset`, `source_ip` filter |
| GET | `/api/detections` | `limit`, `offset`, `severity` filter |
| GET | `/api/detections/{id}` | 404 if not found |
| GET | `/api/incidents` | `limit`, `offset`, `status` filter |
| GET | `/api/incidents/{id}` | Full detail: evidence, timeline (built from real linked events, never synthesized), detection methods used |
| PATCH | `/api/incidents/{id}` | Body: `{"status": "..."}`. Invalid transitions → `409`, not a silent no-op or a `500` |
| GET | `/api/devices` | Discovered implicitly from traffic (`device_tracking.upsert_device`), not a separate registration step |
| GET | `/api/models` | Reads real metadata from `ml/models/*.json`; flags which version is currently pinned |
| GET | `/api/rules` | Introspects the live `RuleEngine` rule instances, including configured thresholds |

## WebSocket

`WS /api/ws/events` — connection manager in `backend/app/api/websocket.py`. Broadcasting is wired up once there's a real event source to watch (the traffic simulator, Phase 17) rather than emitting synthetic events from the API layer itself.

## Error handling

- 404 for missing resources (detection/incident by id)
- 409 for invalid incident status transitions, with the specific disallowed transition in the message — not a generic "bad request"
- Unhandled exceptions are not caught and reformatted at the route level — FastAPI's default 500 behavior applies, and application logs (not the HTTP response) carry the stack trace, so internals never leak to the client.
