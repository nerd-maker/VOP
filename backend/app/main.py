"""
FastAPI application entrypoint for VirtualPharma-India.
"""
from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import admet, auth, batches, bridging, comparison, drug_versions, drugs, population, projects, reports, simulations, translation


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup hooks."""
    if settings.ENVIRONMENT == "development":
        logging.getLogger(__name__).info("Skipping automatic schema creation; use Alembic migrations.")

    try:
        from app.utils.storage import init_buckets

        init_buckets()
    except Exception as exc:
        logging.getLogger(__name__).warning(f"MinIO init warning: {exc}")
    yield


app = FastAPI(
    title="VirtualPharma-India API",
    description=(
        "India-specific virtual drug testing platform. "
        "Built with India-calibrated PBPK parameters from IndiGen, NFHS-5, "
        "and peer-reviewed pharmacogenomics literature."
    ),
    version="0.5.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "https://yourdomain.com",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(drugs.router, prefix="/api/v1/drugs", tags=["drugs"])
app.include_router(drug_versions.router, prefix="/api/v1/drugs", tags=["drug-versions"])
app.include_router(admet.router, prefix="/api/v1/admet", tags=["admet"])
app.include_router(simulations.router, prefix="/api/v1/simulations", tags=["simulations"])
app.include_router(comparison.router, prefix="/api/v1/simulations", tags=["comparison"])
app.include_router(translation.router, prefix="/api/v1/translation", tags=["translation"])
app.include_router(population.router, prefix="/api/v1/population", tags=["population"])
app.include_router(projects.router, prefix="/api/v1/projects", tags=["projects"])
app.include_router(bridging.router, prefix="/api/v1", tags=["bridging"])
app.include_router(batches.router, prefix="/api/v1/simulation-batches", tags=["simulation-batches"])
app.include_router(reports.router, prefix="/api/v1", tags=["reports"])


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "ok", "version": "0.5.0"}
