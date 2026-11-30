from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api import (
    auth,
    dashboard,
    forecasting,
    insights,
    inventory,
    notifications,
    reports,
    risks,
    suppliers,
    transportation,
    warehouses,
)
from backend.app.core.config import get_settings
from database.seed.seed_data import seed_database

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    seed_database(force=False)
    yield


app = FastAPI(
    title="NEXUS SCM API",
    description="AI-Powered Supply Chain Optimization Platform REST API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", tags=["Health"])
def health_check():
    return {"status": "healthy", "service": settings.APP_NAME, "environment": settings.ENVIRONMENT}


app.include_router(auth.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api")
app.include_router(forecasting.router, prefix="/api")
app.include_router(inventory.router, prefix="/api")
app.include_router(warehouses.router, prefix="/api")
app.include_router(suppliers.router, prefix="/api")
app.include_router(transportation.router, prefix="/api")
app.include_router(risks.router, prefix="/api")
app.include_router(insights.router, prefix="/api")
app.include_router(reports.router, prefix="/api")
app.include_router(notifications.router, prefix="/api")
