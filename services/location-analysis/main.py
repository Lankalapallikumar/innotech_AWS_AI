"""
Location Analysis Service for the Urban Civic Issue Prioritization System.
Analyzes geographic context and sensitivity.
"""

import logging
from contextlib import asynccontextmanager
from datetime import datetime

import uvicorn
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware

from shared.config import get_settings
from shared.database import check_database_health_async, create_tables
from shared.geospatial import geospatial_analyzer, seed_sample_geospatial_data
from shared.models.base import HealthCheckResponse
from shared.models.geospatial import LocationAnalysisRequest, LocationAnalysisResult
from shared.redis_client import get_redis_client

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

settings = get_settings()
redis_client = get_redis_client()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    logger.info("Starting Location Analysis Service...")
    
    try:
        # Create database tables
        create_tables()
        
        db_healthy = await check_database_health_async()
        redis_healthy = await redis_client.ping_async()
        
        if not db_healthy:
            logger.error("Database connection failed")
        if not redis_healthy:
            logger.error("Redis connection failed")
        
        # Seed sample geospatial data
        seed_sample_geospatial_data()
            
        logger.info("Location Analysis Service started successfully")
    except Exception as e:
        logger.error(f"Failed to start service: {e}")
    
    yield
    
    logger.info("Shutting down Location Analysis Service...")
    await redis_client.close_async_client()


app = FastAPI(
    title="Location Analysis Service",
    description="Analyzes geographic context and sensitivity",
    version=settings.service_version,
    lifespan=lifespan,
)

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


@app.get("/health", response_model=HealthCheckResponse)
async def health_check():
    """Health check endpoint."""
    dependencies = {}
    
    try:
        db_healthy = await check_database_health_async()
        dependencies["database"] = "healthy" if db_healthy else "unhealthy"
    except Exception as e:
        dependencies["database"] = f"error: {str(e)}"
    
    try:
        redis_healthy = await redis_client.ping_async()
        dependencies["redis"] = "healthy" if redis_healthy else "unhealthy"
    except Exception as e:
        dependencies["redis"] = f"error: {str(e)}"
    
    dependencies["geospatial_data"] = "healthy"
    
    overall_healthy = all(status in ["healthy", "not_implemented"] for status in dependencies.values())
    
    return HealthCheckResponse(
        status="healthy" if overall_healthy else "unhealthy",
        timestamp=datetime.now(),
        version=settings.service_version,
        dependencies=dependencies,
    )


@app.get("/")
async def root():
    return {"service": "Location Analysis Service", "version": settings.service_version, "status": "running"}


@app.post("/analyze", response_model=LocationAnalysisResult)
async def analyze_location(request: LocationAnalysisRequest):
    """Analyze location for risk assessment."""
    try:
        logger.info(f"Analyzing location for complaint {request.complaint_id}")
        
        # Perform location analysis
        result = geospatial_analyzer.analyze_location(
            request.coordinates, 
            request.complaint_id
        )
        
        logger.info(f"Location analysis completed for complaint {request.complaint_id}: "
                   f"risk_level={result.risk_level}, risk_score={result.risk_score}")
        
        return result
        
    except Exception as e:
        logger.error(f"Error analyzing location for complaint {request.complaint_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Location analysis failed: {str(e)}"
        )


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8004, reload=settings.debug, log_level=settings.monitoring.log_level.lower())