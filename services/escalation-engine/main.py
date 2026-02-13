"""
Escalation Engine Service for the Urban Civic Issue Prioritization System.
Determines appropriate workflows and assignments.
"""

import logging
from contextlib import asynccontextmanager
from datetime import datetime

import uvicorn
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware

from shared.config import get_settings
from shared.database import check_database_health_async
from shared.escalation import EscalationRequest, escalation_engine
from shared.models.base import HealthCheckResponse
from shared.redis_client import get_redis_client

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

settings = get_settings()
redis_client = get_redis_client()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    logger.info("Starting Escalation Engine Service...")
    
    try:
        db_healthy = await check_database_health_async()
        redis_healthy = await redis_client.ping_async()
        
        if not db_healthy:
            logger.error("Database connection failed")
        if not redis_healthy:
            logger.error("Redis connection failed")
            
        logger.info("Escalation Engine Service started successfully")
    except Exception as e:
        logger.error(f"Failed to start service: {e}")
    
    yield
    
    logger.info("Shutting down Escalation Engine Service...")
    await redis_client.close_async_client()


app = FastAPI(
    title="Escalation Engine Service",
    description="Determines appropriate workflows and assignments",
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
    return {"service": "Escalation Engine Service", "version": settings.service_version, "status": "running"}


@app.post("/escalate")
async def escalate_complaint(request: dict):
    """Escalate complaint based on severity."""
    try:
        logger.info(f"Processing escalation request for complaint {request.get('complaint_id')}")
        
        # Create escalation request
        escalation_request = EscalationRequest(
            complaint_id=request["complaint_id"],
            severity_level=request["severity_level"],
            issue_type=request["issue_type"],
            municipality_id=request["municipality_id"],
            location_coordinates=(request["latitude"], request["longitude"]),
            citizen_id=request["citizen_id"]
        )
        
        # Process escalation
        result = escalation_engine.escalate_complaint(escalation_request)
        
        logger.info(f"Escalation completed for complaint {request['complaint_id']}: "
                   f"department={result.assigned_department}")
        
        # Return escalation result as dict
        return {
            "complaint_id": result.complaint_id,
            "assigned_department": result.assigned_department,
            "assigned_officer": result.assigned_officer,
            "workflow_type": result.workflow_type,
            "sla_hours": result.sla_hours,
            "priority_level": result.priority_level,
            "escalation_reason": result.escalation_reason,
            "next_review_date": result.next_review_date.isoformat(),
            "notification_recipients": result.notification_recipients
        }
        
    except Exception as e:
        logger.error(f"Error processing escalation: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Escalation processing failed: {str(e)}"
        )


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8006, reload=settings.debug, log_level=settings.monitoring.log_level.lower())