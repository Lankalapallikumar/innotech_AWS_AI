"""
Severity Calculator Service for the Urban Civic Issue Prioritization System.
Combines analysis results using weighted algorithms.
"""

import logging
from contextlib import asynccontextmanager
from datetime import datetime

import uvicorn
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware

from shared.config import get_settings
from shared.database import check_database_health_async
from shared.models.base import HealthCheckResponse
from shared.models.analysis import SeverityAssessment
from shared.redis_client import get_redis_client
from shared.severity import SeverityCalculationRequest, severity_calculator

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

settings = get_settings()
redis_client = get_redis_client()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    logger.info("Starting Severity Calculator Service...")
    
    try:
        db_healthy = await check_database_health_async()
        redis_healthy = await redis_client.ping_async()
        
        if not db_healthy:
            logger.error("Database connection failed")
        if not redis_healthy:
            logger.error("Redis connection failed")
            
        logger.info("Severity Calculator Service started successfully")
    except Exception as e:
        logger.error(f"Failed to start service: {e}")
    
    yield
    
    logger.info("Shutting down Severity Calculator Service...")
    await redis_client.close_async_client()


app = FastAPI(
    title="Severity Calculator Service",
    description="Combines analysis results using weighted algorithms",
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
    
    overall_healthy = all(status == "healthy" for status in dependencies.values())
    
    return HealthCheckResponse(
        status="healthy" if overall_healthy else "unhealthy",
        timestamp=datetime.now(),
        version=settings.service_version,
        dependencies=dependencies,
    )


@app.get("/")
async def root():
    return {"service": "Severity Calculator Service", "version": settings.service_version, "status": "running"}


@app.post("/calculate", response_model=SeverityAssessment)
async def calculate_severity(request: dict):
    """Calculate severity from analysis results."""
    try:
        logger.info(f"Calculating severity for complaint {request.get('complaint_id')}")
        
        # Create calculation request from input
        calc_request = SeverityCalculationRequest(
            complaint_id=request["complaint_id"],
            coordinates=request["coordinates"],
            image_analysis=request.get("image_analysis"),
            voice_analysis=request.get("voice_analysis"),
            location_analysis=request.get("location_analysis"),
            similar_complaints_count=request.get("similar_complaints_count", 0)
        )
        
        # Calculate severity
        result = severity_calculator.calculate_severity(calc_request)
        
        logger.info(f"Severity calculation completed for complaint {request['complaint_id']}: "
                   f"level={result.final_severity}")
        
        return result
        
    except Exception as e:
        logger.error(f"Error calculating severity: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Severity calculation failed: {str(e)}"
        )


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8005, reload=settings.debug, log_level=settings.monitoring.log_level.lower())