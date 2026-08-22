import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    dashboard,
    detections,
    devices,
    incidents,
    models,
    rules,
    simulator,
    system,
    traffic,
    websocket,
)
from app.core.config import settings

logging.basicConfig(level=settings.log_level)

app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in (
    system.router,
    dashboard.router,
    traffic.router,
    detections.router,
    incidents.router,
    devices.router,
    models.router,
    rules.router,
    simulator.router,
    websocket.router,
):
    app.include_router(router)
