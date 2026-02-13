"""
Complaint Ingestion Service for the Urban Civic Issue Prioritization System.
Handles receiving and validating multi-modal complaint data.
"""

import logging
import os
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from typing import List, Optional
from uuid import uuid4
import secrets
import string

import uvicorn
from fastapi import FastAPI, File, Form, HTTPException, UploadFile, status, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from geoalchemy2 import Geography
from geoalchemy2.functions import ST_DWithin, ST_Point

from shared.config import get_settings
from shared.database import check_database_health_async, get_async_db_context, get_async_session
from shared.models.base import BaseResponse, HealthCheckResponse
from shared.models.complaint import (
    Complaint,
    ComplaintCreate,
    ComplaintSubmissionResponse,
    ComplaintResponse,
    ComplaintStatus,
    GPSCoordinates,
    ImageUpload,
    AudioUpload,
    FileUpload,
)
from shared.models.audit import AuditEntry, AuditAction
from shared.redis_client import get_redis_client
from shared.validation import FileValidator, GPSValidator, ContentValidator

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

settings = get_settings()
redis_client = get_redis_client()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    logger.info("Starting Complaint Ingestion Service...")
    
    # Create upload directories
    os.makedirs(settings.upload.upload_path, exist_ok=True)
    os.makedirs(settings.upload.temp_path, exist_ok=True)
    
    # Test connections
    try:
        db_healthy = await check_database_health_async()
        redis_healthy = await redis_client.ping_async()
        
        if not db_healthy:
            logger.error("Database connection failed")
        if not redis_healthy:
            logger.error("Redis connection failed")
            
        logger.info("Complaint Ingestion Service started successfully")
    except Exception as e:
        logger.error(f"Failed to start service: {e}")
    
    yield
    
    # Cleanup
    logger.info("Shutting down Complaint Ingestion Service...")
    await redis_client.close_async_client()


# Create FastAPI application
app = FastAPI(
    title="Complaint Ingestion Service",
    description="Receives and validates multi-modal complaint data",
    version=settings.service_version,
    lifespan=lifespan,
)

# Add middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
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
    
    # Check upload directory
    try:
        upload_accessible = os.path.exists(settings.upload.upload_path) and os.access(
            settings.upload.upload_path, os.W_OK
        )
        dependencies["upload_directory"] = "healthy" if upload_accessible else "unhealthy"
    except Exception as e:
        dependencies["upload_directory"] = f"error: {str(e)}"
    
    overall_healthy = all(
        status == "healthy" for status in dependencies.values()
    )
    
    return HealthCheckResponse(
        status="healthy" if overall_healthy else "unhealthy",
        timestamp=datetime.now(),
        version=settings.service_version,
        dependencies=dependencies,
    )


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": "Complaint Ingestion Service",
        "version": settings.service_version,
        "status": "running",
    }


def generate_tracking_number() -> str:
    """Generate a human-readable tracking number."""
    # Format: YYYY-MMDD-XXXX (year-monthday-random)
    now = datetime.now()
    date_part = now.strftime("%Y-%m%d")
    
    # Generate 4-character random suffix
    chars = string.ascii_uppercase + string.digits
    random_part = ''.join(secrets.choice(chars) for _ in range(4))
    
    return f"{date_part}-{random_part}"


async def count_similar_complaints(
    session: AsyncSession, 
    latitude: float, 
    longitude: float, 
    radius_meters: float = 500,
    time_window_hours: int = 24
) -> int:
    """
    Count similar complaints in geographic proximity within time window.
    
    Args:
        session: Database session
        latitude: Complaint latitude
        longitude: Complaint longitude
        radius_meters: Search radius in meters
        time_window_hours: Time window in hours
        
    Returns:
        Count of similar complaints
    """
    try:
        # Calculate time threshold
        time_threshold = datetime.now() - timedelta(hours=time_window_hours)
        
        # Create point for the new complaint location
        point = ST_Point(longitude, latitude)
        
        # Query for complaints within radius and time window
        query = select(func.count(Complaint.id)).where(
            and_(
                ST_DWithin(
                    ST_Point(Complaint.longitude, Complaint.latitude),
                    point,
                    radius_meters
                ),
                Complaint.created_at >= time_threshold,
                Complaint.status != ComplaintStatus.REJECTED
            )
        )
        
        result = await session.execute(query)
        count = result.scalar() or 0
        
        return count
        
    except Exception as e:
        logger.error(f"Error counting similar complaints: {e}")
        return 0


async def save_complaint_to_database(
    session: AsyncSession,
    complaint_data: ComplaintCreate,
    complaint_id: str,
    tracking_number: str,
    image_paths: List[str],
    audio_path: Optional[str],
    similar_count: int
) -> Complaint:
    """Save complaint to database with all metadata."""
    
    # Prepare image data
    images_json = []
    for i, path in enumerate(image_paths):
        # In a real implementation, you'd extract actual image metadata
        images_json.append({
            "filename": f"image_{i}.jpg",
            "content_type": "image/jpeg",
            "size_bytes": 1000000,  # Placeholder
            "width": 1920,  # Placeholder
            "height": 1080,  # Placeholder
            "file_path": path
        })
    
    # Prepare audio data
    audio_json = None
    if audio_path:
        audio_json = {
            "filename": "audio.mp3",
            "content_type": "audio/mpeg",
            "size_bytes": 5000000,  # Placeholder
            "duration_seconds": 30.0,  # Placeholder
            "file_path": audio_path
        }
    
    # Create complaint record
    complaint = Complaint(
        id=complaint_id,
        citizen_id=complaint_data.citizen_id,
        status=ComplaintStatus.SUBMITTED,
        latitude=complaint_data.location.latitude,
        longitude=complaint_data.location.longitude,
        location_accuracy=complaint_data.location.accuracy,
        altitude=complaint_data.location.altitude,
        heading=complaint_data.location.heading,
        speed=complaint_data.location.speed,
        description=complaint_data.description,
        images=images_json,
        audio_file=audio_json,
        contact_phone=complaint_data.contact_phone,
        contact_email=complaint_data.contact_email,
        device_info=complaint_data.device_info,
        app_version=complaint_data.app_version,
        tracking_number=tracking_number,
        similar_complaint_count=similar_count,
        processing_started_at=datetime.now()
    )
    
    session.add(complaint)
    await session.flush()  # Get the ID
    
    # Create audit entry
    audit_entry = AuditEntry(
        complaint_id=complaint.id,
        action=AuditAction.COMPLAINT_SUBMITTED,
        actor="SYSTEM",
        details={
            "citizen_id": complaint_data.citizen_id,
            "location": {
                "latitude": complaint_data.location.latitude,
                "longitude": complaint_data.location.longitude
            },
            "has_images": len(image_paths) > 0,
            "has_audio": audio_path is not None,
            "similar_complaints": similar_count
        },
        reasoning="Complaint submitted by citizen through ingestion service"
    )
    
    session.add(audit_entry)
    await session.commit()
    
    return complaint


def validate_file_upload(file: UploadFile, allowed_types: List[str]) -> bool:
    """Validate uploaded file."""
    if not file.content_type:
        return False
    
    if file.content_type not in allowed_types:
        return False
    
    if file.size and file.size > settings.upload.max_file_size:
        return False
    
    return True


async def save_uploaded_file(file: UploadFile, complaint_id: str) -> str:
    """Save uploaded file and return file path."""
    # Create complaint-specific directory
    complaint_dir = os.path.join(settings.upload.upload_path, complaint_id)
    os.makedirs(complaint_dir, exist_ok=True)
    
    # Generate unique filename
    file_extension = file.filename.split(".")[-1] if file.filename else "bin"
    filename = f"{uuid4()}.{file_extension}"
    file_path = os.path.join(complaint_dir, filename)
    
    # Save file
    with open(file_path, "wb") as buffer:
        content = await file.read()
        buffer.write(content)
    
    return file_path


@app.post("/complaints", response_model=ComplaintSubmissionResponse)
async def submit_complaint(
    citizen_id: str = Form(...),
    latitude: float = Form(...),
    longitude: float = Form(...),
    accuracy: Optional[float] = Form(None),
    altitude: Optional[float] = Form(None),
    heading: Optional[float] = Form(None),
    speed: Optional[float] = Form(None),
    description: Optional[str] = Form(None),
    contact_phone: Optional[str] = Form(None),
    contact_email: Optional[str] = Form(None),
    device_info: Optional[str] = Form(None),
    app_version: Optional[str] = Form(None),
    images: List[UploadFile] = File(default=[]),
    audio: Optional[UploadFile] = File(None),
    session: AsyncSession = Depends(get_async_session),
):
    """Submit a new complaint with multi-modal data and geographic aggregation."""
    try:
        # Validate GPS coordinates
        try:
            location = GPSCoordinates(
                latitude=latitude,
                longitude=longitude,
                accuracy=accuracy,
                altitude=altitude,
                heading=heading,
                speed=speed,
            )
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid GPS coordinates: {str(e)}",
            )
        
        # Additional GPS validation using utility
        gps_valid, gps_errors = GPSValidator.validate_coordinates(latitude, longitude)
        if not gps_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"GPS validation failed: {'; '.join(gps_errors)}",
            )
        
        # Validate description if provided
        if description:
            desc_valid, desc_errors = ContentValidator.validate_text_content(description)
            if not desc_valid:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Description validation failed: {'; '.join(desc_errors)}",
                )
        
        # Validate contact information if provided
        if contact_phone or contact_email:
            contact_valid, contact_errors = ContentValidator.validate_contact_info(
                contact_phone, contact_email
            )
            if not contact_valid:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Contact validation failed: {'; '.join(contact_errors)}",
                )
        
        # Validate file uploads
        if len(images) > settings.upload.max_files_per_complaint:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Maximum {settings.upload.max_files_per_complaint} images allowed",
            )
        
        # Validate image files
        for image in images:
            if not validate_file_upload(image, settings.upload.allowed_image_types):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid image file: {image.filename}",
                )
        
        # Validate audio file
        if audio and not validate_file_upload(audio, settings.upload.allowed_audio_types):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid audio file: {audio.filename}",
            )
        
        # Check for sufficient content
        has_description = description and len(description.strip()) > 0
        has_images = len(images) > 0 and any(img.filename for img in images)
        has_audio = audio and audio.filename
        
        if not (has_description or has_images or has_audio):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Complaint must include at least one of: description, images, or audio",
            )
        
        # Generate complaint ID and tracking number
        complaint_id = str(uuid4())
        tracking_number = generate_tracking_number()
        
        # Count similar complaints in the area
        similar_count = await count_similar_complaints(
            session, latitude, longitude
        )
        
        # Save uploaded files
        image_paths = []
        for image in images:
            if image.filename:  # Skip empty files
                file_path = await save_uploaded_file(image, complaint_id)
                image_paths.append(file_path)
        
        audio_path = None
        if audio and audio.filename:
            audio_path = await save_uploaded_file(audio, complaint_id)
        
        # Create complaint data model for validation
        complaint_data = ComplaintCreate(
            citizen_id=citizen_id,
            location=location,
            description=description,
            images=[],  # Will be populated with actual file data
            audio_file=None,  # Will be populated with actual file data
            contact_phone=contact_phone,
            contact_email=contact_email,
            device_info=device_info,
            app_version=app_version,
        )
        
        # Save to database
        complaint = await save_complaint_to_database(
            session=session,
            complaint_data=complaint_data,
            complaint_id=complaint_id,
            tracking_number=tracking_number,
            image_paths=image_paths,
            audio_path=audio_path,
            similar_count=similar_count
        )
        
        # Cache complaint for quick access
        await redis_client.cache_set_async(
            f"complaint:{complaint_id}",
            {
                "id": complaint_id,
                "status": ComplaintStatus.SUBMITTED.value,
                "tracking_number": tracking_number,
                "citizen_id": citizen_id,
                "similar_count": similar_count,
            },
            expire=3600,  # 1 hour
        )
        
        # Trigger processing pipeline (placeholder for now)
        await redis_client.publish_async(
            "complaint_submitted",
            {
                "complaint_id": complaint_id,
                "priority": "high" if similar_count > 5 else "normal"
            }
        )
        
        logger.info(f"Complaint {complaint_id} submitted successfully with {similar_count} similar complaints")
        
        # Calculate estimated processing time based on similar complaints
        base_time = 30  # 30 minutes base
        if similar_count > 10:
            estimated_time = 15  # High priority - 15 minutes
        elif similar_count > 5:
            estimated_time = 20  # Medium priority - 20 minutes
        else:
            estimated_time = base_time
        
        # Prepare next steps information
        next_steps = [
            "Your complaint has been received and assigned a tracking number",
            "Our AI system will analyze your submission for severity assessment",
            "You will receive updates via your provided contact information",
        ]
        
        if similar_count > 0:
            next_steps.append(f"We found {similar_count} similar complaints in your area - this may expedite processing")
        
        contact_methods = []
        if contact_phone:
            contact_methods.append("SMS notifications to your phone")
        if contact_email:
            contact_methods.append("Email updates")
        if not contact_methods:
            contact_methods.append("Check status using your tracking number")
        
        return ComplaintSubmissionResponse(
            complaint_id=complaint.id,
            status=complaint.status,
            estimated_processing_time=estimated_time,
            tracking_number=tracking_number,
            submission_timestamp=complaint.created_at,
            images_processed=len(image_paths),
            audio_processed=audio_path is not None,
            next_steps=next_steps,
            contact_methods=contact_methods,
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error submitting complaint: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


@app.get("/complaints/{complaint_id}", response_model=ComplaintResponse)
async def get_complaint(
    complaint_id: str,
    session: AsyncSession = Depends(get_async_session)
):
    """Get complaint by ID with full details."""
    try:
        # Query database for complaint
        query = select(Complaint).where(Complaint.id == complaint_id)
        result = await session.execute(query)
        complaint = result.scalar_one_or_none()
        
        if not complaint:
            # Try cache as fallback
            complaint_data = await redis_client.cache_get_async(f"complaint:{complaint_id}")
            if not complaint_data:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Complaint not found",
                )
            
            # Return cached data (limited information)
            return BaseResponse(
                success=True,
                message="Complaint retrieved from cache",
                data=complaint_data,
            )
        
        # Convert to response model
        response = ComplaintResponse.from_orm(complaint)
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving complaint {complaint_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


@app.get("/complaints/tracking/{tracking_number}", response_model=ComplaintResponse)
async def get_complaint_by_tracking(
    tracking_number: str,
    session: AsyncSession = Depends(get_async_session)
):
    """Get complaint by tracking number."""
    try:
        # Query database for complaint by tracking number
        query = select(Complaint).where(Complaint.tracking_number == tracking_number)
        result = await session.execute(query)
        complaint = result.scalar_one_or_none()
        
        if not complaint:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Complaint not found with that tracking number",
            )
        
        # Convert to response model
        response = ComplaintResponse.from_orm(complaint)
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving complaint by tracking {tracking_number}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


@app.get("/complaints/area/similar")
async def get_similar_complaints_in_area(
    latitude: float,
    longitude: float,
    radius_meters: float = 500,
    time_window_hours: int = 24,
    session: AsyncSession = Depends(get_async_session)
):
    """Get count of similar complaints in geographic area."""
    try:
        # Validate coordinates
        gps_valid, gps_errors = GPSValidator.validate_coordinates(latitude, longitude)
        if not gps_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid coordinates: {'; '.join(gps_errors)}",
            )
        
        # Count similar complaints
        similar_count = await count_similar_complaints(
            session, latitude, longitude, radius_meters, time_window_hours
        )
        
        return BaseResponse(
            success=True,
            message="Similar complaints counted successfully",
            data={
                "location": {"latitude": latitude, "longitude": longitude},
                "radius_meters": radius_meters,
                "time_window_hours": time_window_hours,
                "similar_complaints": similar_count,
            },
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error counting similar complaints: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


@app.post("/complaints/validate")
async def validate_complaint_data(
    citizen_id: str = Form(...),
    latitude: float = Form(...),
    longitude: float = Form(...),
    accuracy: Optional[float] = Form(None),
    description: Optional[str] = Form(None),
    contact_phone: Optional[str] = Form(None),
    contact_email: Optional[str] = Form(None),
    images: List[UploadFile] = File(default=[]),
    audio: Optional[UploadFile] = File(None),
):
    """Validate complaint data without submitting."""
    try:
        errors = []
        warnings = []
        
        # Validate GPS coordinates
        try:
            location = GPSCoordinates(
                latitude=latitude,
                longitude=longitude,
                accuracy=accuracy,
            )
        except ValueError as e:
            errors.append({
                "field": "location",
                "message": str(e),
                "code": "INVALID_GPS"
            })
        
        # Additional GPS validation
        gps_valid, gps_errors = GPSValidator.validate_coordinates(latitude, longitude)
        if not gps_valid:
            for error in gps_errors:
                errors.append({
                    "field": "location",
                    "message": error,
                    "code": "GPS_VALIDATION_FAILED"
                })
        
        # Validate description
        if description:
            desc_valid, desc_errors = ContentValidator.validate_text_content(description)
            if not desc_valid:
                for error in desc_errors:
                    errors.append({
                        "field": "description",
                        "message": error,
                        "code": "INVALID_DESCRIPTION"
                    })
        
        # Validate contact info
        if contact_phone or contact_email:
            contact_valid, contact_errors = ContentValidator.validate_contact_info(
                contact_phone, contact_email
            )
            if not contact_valid:
                for error in contact_errors:
                    errors.append({
                        "field": "contact",
                        "message": error,
                        "code": "INVALID_CONTACT"
                    })
        
        # Validate files
        if len(images) > settings.upload.max_files_per_complaint:
            errors.append({
                "field": "images",
                "message": f"Maximum {settings.upload.max_files_per_complaint} images allowed",
                "code": "TOO_MANY_IMAGES"
            })
        
        # Check for sufficient content
        has_description = description and len(description.strip()) > 0
        has_images = len(images) > 0 and any(img.filename for img in images)
        has_audio = audio and audio.filename
        
        if not (has_description or has_images or has_audio):
            errors.append({
                "field": "content",
                "message": "Complaint must include at least one of: description, images, or audio",
                "code": "INSUFFICIENT_CONTENT"
            })
        
        return BaseResponse(
            success=len(errors) == 0,
            message="Validation completed",
            data={
                "valid": len(errors) == 0,
                "errors": errors,
                "warnings": warnings,
                "supported_image_types": settings.upload.allowed_image_types,
                "supported_audio_types": settings.upload.allowed_audio_types,
                "max_image_size_mb": settings.upload.max_file_size // (1024 * 1024),
                "max_images": settings.upload.max_files_per_complaint,
            },
        )
        
    except Exception as e:
        logger.error(f"Error validating complaint data: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8001,
        reload=settings.debug,
        log_level=settings.monitoring.log_level.lower(),
    )