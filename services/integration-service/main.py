"""
Integration Service for the Urban Civic Issue Prioritization System.
Manages connections to municipal systems.
"""

import logging
from contextlib import asynccontextmanager
from datetime import datetime

import uvicorn
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware

from shared.config import get_settings
from shared.database import check_database_health_async
from shared.integration import municipal_integration, data_exporter
from shared.models.base import HealthCheckResponse
from shared.redis_client import get_redis_client

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

settings = get_settings()
redis_client = get_redis_client()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    logger.info("Starting Integration Service...")
    
    try:
        db_healthy = await check_database_health_async()
        redis_healthy = await redis_client.ping_async()
        
        if not db_healthy:
            logger.error("Database connection failed")
        if not redis_healthy:
            logger.error("Redis connection failed")
            
        logger.info("Integration Service started successfully")
    except Exception as e:
        logger.error(f"Failed to start service: {e}")
    
    yield
    
    logger.info("Shutting down Integration Service...")
    await redis_client.close_async_client()


app = FastAPI(
    title="Integration Service",
    description="Manages connections to municipal systems",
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
    
    # Check municipal API configuration
    if settings.integration.municipal_api_base_url:
        dependencies["municipal_api"] = "configured"
    else:
        dependencies["municipal_api"] = "not_configured"
    
    overall_healthy = all(status in ["healthy", "configured", "not_configured"] for status in dependencies.values())
    
    return HealthCheckResponse(
        status="healthy" if overall_healthy else "unhealthy",
        timestamp=datetime.now(),
        version=settings.service_version,
        dependencies=dependencies,
    )


@app.get("/")
async def root():
    return {"service": "Integration Service", "version": settings.service_version, "status": "running"}


@app.post("/sync")
async def sync_with_municipal_system(request: dict):
    """Sync complaint data with municipal systems."""
    try:
        logger.info(f"Syncing complaint {request.get('complaint_id')} with municipal system")
        
        # Sync with municipal database
        sync_result = await municipal_integration.sync_complaint_data(request)
        
        if sync_result["success"]:
            return {
                "success": True,
                "message": "Successfully synced with municipal system",
                "sync_id": sync_result.get("sync_id")
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Sync failed: {sync_result.get('error')}"
            )
            
    except Exception as e:
        logger.error(f"Error syncing with municipal system: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Municipal system sync failed: {str(e)}"
        )


@app.post("/create-ticket")
async def create_municipal_ticket(request: dict):
    """Create a ticket in the municipal system."""
    try:
        logger.info(f"Creating municipal ticket for complaint {request.get('complaint_id')}")
        
        result = await municipal_integration.create_ticket(request)
        
        if result["success"]:
            return {
                "success": True,
                "municipal_ticket_id": result.get("municipal_ticket_id"),
                "ticket_number": result.get("ticket_number")
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Ticket creation failed: {result.get('error')}"
            )
            
    except Exception as e:
        logger.error(f"Error creating municipal ticket: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Municipal ticket creation failed: {str(e)}"
        )


@app.put("/update-ticket/{ticket_id}")
async def update_municipal_ticket(ticket_id: str, request: dict):
    """Update ticket status in municipal system."""
    try:
        logger.info(f"Updating municipal ticket {ticket_id}")
        
        result = await municipal_integration.update_ticket_status(
            ticket_id, 
            request.get("status"), 
            request.get("notes", "")
        )
        
        if result["success"]:
            return {"success": True, "updated_at": result.get("updated_at")}
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Ticket update failed: {result.get('error')}"
            )
            
    except Exception as e:
        logger.error(f"Error updating municipal ticket: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Municipal ticket update failed: {str(e)}"
        )


@app.get("/departments")
async def get_departments():
    """Get list of departments from municipal system."""
    try:
        departments = await municipal_integration.get_departments()
        return {"departments": departments}
        
    except Exception as e:
        logger.error(f"Error fetching departments: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch departments: {str(e)}"
        )


@app.get("/officers")
async def get_officers(department_id: str = None):
    """Get list of officers from municipal system."""
    try:
        officers = await municipal_integration.get_officers(department_id)
        return {"officers": officers}
        
    except Exception as e:
        logger.error(f"Error fetching officers: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch officers: {str(e)}"
        )


@app.post("/mobile/status")
async def get_complaint_status_mobile(request: dict):
    """Get complaint status for mobile app."""
    try:
        complaint_id = request.get("complaint_id")
        if not complaint_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="complaint_id is required"
            )
        
        logger.info(f"Fetching status for complaint {complaint_id} (mobile)")
        
        # Get status from database or municipal system
        status_data = await municipal_integration.get_complaint_status(complaint_id)
        
        return {
            "complaint_id": complaint_id,
            "status": status_data.get("status"),
            "last_updated": status_data.get("last_updated"),
            "assigned_department": status_data.get("assigned_department"),
            "estimated_resolution": status_data.get("estimated_resolution"),
            "progress_notes": status_data.get("progress_notes", [])
        }
        
    except Exception as e:
        logger.error(f"Error fetching mobile status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Status fetch failed: {str(e)}"
        )


@app.post("/mobile/submit")
async def submit_complaint_mobile(request: dict):
    """Submit complaint through mobile app API."""
    try:
        logger.info("Processing mobile complaint submission")
        
        # Validate mobile submission format
        required_fields = ["description", "latitude", "longitude"]
        for field in required_fields:
            if field not in request:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Missing required field: {field}"
                )
        
        # Forward to complaint ingestion service
        # In a real implementation, this would call the complaint-ingestion service
        return {
            "success": True,
            "complaint_id": f"mobile_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            "message": "Complaint submitted successfully",
            "estimated_processing_time": "15-30 minutes"
        }
        
    except Exception as e:
        logger.error(f"Error processing mobile submission: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Mobile submission failed: {str(e)}"
        )


@app.post("/export")
async def export_data(request: dict):
    """Export complaint data in specified format."""
    try:
        complaints = request.get("complaints", [])
        format = request.get("format", "json")
        
        logger.info(f"Exporting {len(complaints)} complaints in {format} format")
        
        exported_data = data_exporter.export_complaints(complaints, format)
        
        return {
            "success": True,
            "format": format,
            "data": exported_data,
            "count": len(complaints)
        }
        
    except Exception as e:
        logger.error(f"Error exporting data: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Data export failed: {str(e)}"
        )


@app.post("/sso/login")
async def sso_login(request: dict):
    """Handle SSO login from municipal authentication system."""
    try:
        token = request.get("sso_token")
        if not token:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="SSO token is required"
            )
        
        logger.info("Processing SSO login")
        
        # Validate SSO token with municipal system
        user_info = await municipal_integration.validate_sso_token(token)
        
        if user_info["valid"]:
            return {
                "success": True,
                "user_id": user_info.get("user_id"),
                "role": user_info.get("role"),
                "department": user_info.get("department"),
                "permissions": user_info.get("permissions", [])
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid SSO token"
            )
            
    except Exception as e:
        logger.error(f"Error processing SSO login: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"SSO login failed: {str(e)}"
        )


@app.get("/test-connection")
async def test_municipal_connection():
    """Test connection to municipal API."""
    try:
        result = await municipal_integration.test_connection()
        return result
        
    except Exception as e:
        logger.error(f"Error testing municipal connection: {e}")
        return {
            "success": False,
            "status": "error",
            "error": str(e)
        }


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8009, reload=settings.debug, log_level=settings.monitoring.log_level.lower())