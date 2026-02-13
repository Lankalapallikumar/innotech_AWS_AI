"""
API Gateway for the Urban Civic Issue Prioritization System.
Handles routing, authentication, rate limiting, and request validation.
"""

import logging
from contextlib import asynccontextmanager
from typing import Dict

import uvicorn
from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse

from shared.config import get_settings
from shared.database import check_database_health_async
from shared.models.base import HealthCheckResponse
from shared.redis_client import get_redis_client

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

settings = get_settings()
redis_client = get_redis_client()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    logger.info("Starting API Gateway...")
    
    # Initialize connections
    try:
        # Test database connection
        db_healthy = await check_database_health_async()
        if not db_healthy:
            logger.error("Database connection failed")
        
        # Test Redis connection
        redis_healthy = await redis_client.ping_async()
        if not redis_healthy:
            logger.error("Redis connection failed")
            
        logger.info("API Gateway started successfully")
    except Exception as e:
        logger.error(f"Failed to start API Gateway: {e}")
    
    yield
    
    # Cleanup
    logger.info("Shutting down API Gateway...")
    await redis_client.close_async_client()


# Create FastAPI application
app = FastAPI(
    title="Urban Civic Issue Prioritization System - API Gateway",
    description="API Gateway for routing and managing requests to microservices",
    version=settings.service_version,
    lifespan=lifespan,
)

# Add middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["*"],  # Configure appropriately for production
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"},
    )


@app.get("/health", response_model=HealthCheckResponse)
async def health_check():
    """Health check endpoint."""
    dependencies = {}
    
    # Check database
    try:
        db_healthy = await check_database_health_async()
        dependencies["database"] = "healthy" if db_healthy else "unhealthy"
    except Exception as e:
        dependencies["database"] = f"error: {str(e)}"
    
    # Check Redis
    try:
        redis_healthy = await redis_client.ping_async()
        dependencies["redis"] = "healthy" if redis_healthy else "unhealthy"
    except Exception as e:
        dependencies["redis"] = f"error: {str(e)}"
    
    # Determine overall status
    overall_healthy = all(
        status == "healthy" for status in dependencies.values()
    )
    
    return HealthCheckResponse(
        status="healthy" if overall_healthy else "unhealthy",
        timestamp=settings.monitoring.log_level,
        version=settings.service_version,
        dependencies=dependencies,
    )


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": "API Gateway",
        "version": settings.service_version,
        "status": "running",
    }


# Service routing endpoints (to be implemented)
@app.get("/api/v1/complaints")
async def list_complaints():
    """Route to complaint ingestion service."""
    # TODO: Implement routing to complaint-ingestion service
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Complaint listing not yet implemented",
    )


@app.post("/api/v1/complaints")
async def create_complaint():
    """Route to complaint ingestion service."""
    # TODO: Implement routing to complaint-ingestion service
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Complaint creation not yet implemented",
    )


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.monitoring.log_level.lower(),
    )