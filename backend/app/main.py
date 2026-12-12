from contextlib import asynccontextmanager
from fastapi import FastAPI
from backend.app.api import spatial
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.agents import router as agents_router
from backend.app.api.emergency import router as emergency_router
from backend.app.api.geospatial import router as geo_router
from backend.app.api.health import router as health_router
from backend.app.api.india import router as india_router
from backend.app.api.predictions import router as predictions_router
from backend.app.api.telemetry import router as telemetry_router
from backend.app.api.traffic import router as traffic_router
from backend.app.core.config import get_settings
from backend.app.core.logging import setup_logging
from backend.app.database.session import check_db_connection

logger = setup_logging()
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    db_ok, db_msg = check_db_connection()
    if db_ok:
        logger.info("Database verified on startup: %s", db_msg)
    else:
        logger.error("Database connection warning on startup: %s", db_msg)
    yield
    logger.info("Shutting down Autonomous Urban Intelligence backend.")


app = FastAPI(
    title="Autonomous Urban Intelligence — India",
    description="National AI-Powered Smart City Digital Twin & Multi-Agent Coordinator for India",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(geo_router)
app.include_router(telemetry_router)
app.include_router(traffic_router)
app.include_router(predictions_router)
app.include_router(agents_router)
app.include_router(emergency_router)
app.include_router(india_router)
app.include_router(spatial.router)


@app.get("/")
def root():
    return {
        "service": "Autonomous Urban Intelligence — India",
        "version": "2.0.0",
        "docs": "/docs",
        "india_search": "/api/v1/india/search?q=Delhi",
        "india_analyze": "/api/v1/india/analyze?lat=28.6139&lon=77.2090",
        "ws_stream": "/ws/urban-stream",
    }
