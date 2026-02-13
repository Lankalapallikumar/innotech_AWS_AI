"""
Audit Service for the Urban Civic Issue Prioritization System.
Maintains complete decision trails and transparency reports.
"""

import logging
from contextlib import asynccontextmanager
from datetime import datetime

import uvicorn
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware

from shared.audit import audit_logger
from shared.config import get_settings
from shared.database import check_database_health_async, create_tables
from shared.models.audit import AuditEntryCreate, TransparencyReport
from shared.models.base import HealthCheckResponse
from shared.redis_client import get_redis_client

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

settings = get_settings()
redis_client = get_redis_client()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    logger.info("Starting Audit Service...")
    
    try:
        # Create database tables
        create_tables()
        
        db_healthy = await check_database_health_async()
        redis_healthy = await redis_client.ping_async()
        
        if not db_healthy:
            logger.error("Database connection failed")
        if not redis_healthy:
            logger.error("Redis connection failed")
            
        logger.info("Audit Service started successfully")
    except Exception as e:
        logger.error(f"Failed to start service: {e}")
    
    yield
    
    logger.info("Shutting down Audit Service...")
    await redis_client.close_async_client()


app = FastAPI(
    title="Audit Service",
    description="Maintains complete decision trails and transparency reports",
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
    return {"service": "Audit Service", "version": settings.service_version, "status": "running"}


@app.post("/log")
async def log_audit_entry(entry: AuditEntryCreate):
    """Log audit entry for a complaint action."""
    try:
        logger.info(f"Logging audit entry for complaint {entry.complaint_id}: {entry.action}")
        
        success = audit_logger.log_entry(
            complaint_id=entry.complaint_id,
            action=entry.action,
            actor=entry.actor,
            actor_id=entry.actor_id,
            details=entry.details,
            reasoning=entry.reasoning
        )
        
        if success:
            return {"success": True, "message": "Audit entry logged successfully"}
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to log audit entry"
            )
            
    except Exception as e:
        logger.error(f"Error logging audit entry: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Audit logging failed: {str(e)}"
        )


@app.get("/transparency/{complaint_id}", response_model=TransparencyReport)
async def get_transparency_report(complaint_id: str):
    """Get transparency report for a complaint."""
    try:
        logger.info(f"Generating transparency report for complaint {complaint_id}")
        
        report = audit_logger.generate_transparency_report(complaint_id)
        
        if report:
            return report
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No audit trail found for complaint {complaint_id}"
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating transparency report: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Transparency report generation failed: {str(e)}"
        )


@app.get("/audit-trail/{complaint_id}")
async def get_audit_trail(complaint_id: str):
    """Get complete audit trail for a complaint."""
    try:
        logger.info(f"Retrieving audit trail for complaint {complaint_id}")
        
        entries = audit_logger.get_audit_trail(complaint_id)
        
        # Convert to dict format for JSON response
        trail = []
        for entry in entries:
            trail.append({
                "id": entry.id,
                "complaint_id": entry.complaint_id,
                "action": entry.action.value,
                "actor": entry.actor.value,
                "actor_id": entry.actor_id,
                "details": entry.details,
                "reasoning": entry.reasoning,
                "timestamp": entry.timestamp.isoformat()
            })
        
        return {
            "complaint_id": complaint_id,
            "total_entries": len(trail),
            "audit_trail": trail
        }
        
    except Exception as e:
        logger.error(f"Error retrieving audit trail: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Audit trail retrieval failed: {str(e)}"
        )


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8008, reload=settings.debug, log_level=settings.monitoring.log_level.lower())