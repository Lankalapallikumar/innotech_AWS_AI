"""
Notification Service for the Urban Civic Issue Prioritization System.
Handles real-time updates to citizens and authorities.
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
from shared.redis_client import get_redis_client

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

settings = get_settings()
redis_client = get_redis_client()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    logger.info("Starting Notification Service...")
    
    try:
        db_healthy = await check_database_health_async()
        redis_healthy = await redis_client.ping_async()
        
        if not db_healthy:
            logger.error("Database connection failed")
        if not redis_healthy:
            logger.error("Redis connection failed")
            
        logger.info("Notification Service started successfully")
    except Exception as e:
        logger.error(f"Failed to start service: {e}")
    
    yield
    
    logger.info("Shutting down Notification Service...")
    await redis_client.close_async_client()


app = FastAPI(
    title="Notification Service",
    description="Handles real-time updates to citizens and authorities",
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
    
    # Check email configuration
    if settings.email.smtp_host:
        dependencies["email"] = "configured"
    else:
        dependencies["email"] = "not_configured"
    
    overall_healthy = all(status in ["healthy", "configured", "not_configured"] for status in dependencies.values())
    
    return HealthCheckResponse(
        status="healthy" if overall_healthy else "unhealthy",
        timestamp=datetime.now(),
        version=settings.service_version,
        dependencies=dependencies,
    )


@app.get("/")
async def root():
    return {"service": "Notification Service", "version": settings.service_version, "status": "running"}


@app.post("/send")
async def send_notification():
    """Send notification to citizen or authority."""
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Notification sending not yet implemented")


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8007, reload=settings.debug, log_level=settings.monitoring.log_level.lower())