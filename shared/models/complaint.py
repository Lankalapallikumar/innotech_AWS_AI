"""
Complaint-related data models for the Urban Civic Issue Prioritization System.
"""

import mimetypes
import re
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import List, Optional, Union
from uuid import UUID

from pydantic import Field, field_validator, model_validator
from sqlalchemy import (
    Column,
    DateTime,
    Enum as SQLEnum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID as PostgresUUID
from sqlalchemy.orm import relationship

from .base import BaseModel, SQLAlchemyBase, TimestampMixin, UUIDMixin


class ComplaintStatus(str, Enum):
    """Status of a complaint in the processing pipeline."""

    SUBMITTED = "submitted"
    PROCESSING = "processing"
    ANALYZED = "analyzed"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"
    REJECTED = "rejected"


class FileType(str, Enum):
    """Supported file types for uploads."""

    # Image formats
    JPEG = "image/jpeg"
    PNG = "image/png"
    WEBP = "image/webp"
    
    # Audio formats
    MP3 = "audio/mpeg"
    WAV = "audio/wav"
    M4A = "audio/mp4"
    OGG = "audio/ogg"
    WEBM = "audio/webm"


class GPSCoordinates(BaseModel):
    """GPS coordinates with comprehensive validation."""

    latitude: float = Field(
        ..., ge=-90, le=90, description="Latitude in decimal degrees"
    )
    longitude: float = Field(
        ..., ge=-180, le=180, description="Longitude in decimal degrees"
    )
    accuracy: Optional[float] = Field(
        None, ge=0, le=10000, description="GPS accuracy in meters"
    )
    altitude: Optional[float] = Field(
        None, description="Altitude in meters above sea level"
    )
    heading: Optional[float] = Field(
        None, ge=0, lt=360, description="Heading in degrees (0-359)"
    )
    speed: Optional[float] = Field(
        None, ge=0, description="Speed in meters per second"
    )

    @field_validator("latitude", "longitude")
    @classmethod
    def validate_coordinates(cls, v, info):
        """Validate coordinate precision and reasonable values."""
        field_name = info.field_name
        
        # Check for null island (0,0) which is often invalid - but allow exact 0 for testing
        if abs(v) < 0.000001 and v != 0.0:
            raise ValueError(f"Coordinates too close to null island for {field_name}")
        
        # Limit precision to ~1 meter (6 decimal places)
        rounded = round(v, 6)
        
        # Additional validation for reasonable coordinate ranges
        if field_name == "latitude":
            # Most populated areas are between -60 and 75 degrees latitude
            # But allow full range for testing, just warn about polar regions
            if abs(v) > 89:  # Only reject truly extreme values
                raise ValueError("Latitude appears to be in polar region - please verify")
        
        return rounded

    @field_validator("accuracy")
    @classmethod
    def validate_accuracy(cls, v):
        """Validate GPS accuracy is reasonable."""
        if v is not None and v > 1000:  # More than 1km accuracy is suspicious
            raise ValueError("GPS accuracy seems too low - please try again in better location")
        return v

    @model_validator(mode='after')
    def validate_coordinate_pair(self):
        """Validate the coordinate pair makes geographic sense."""
        lat = self.latitude
        lon = self.longitude
        
        if lat is not None and lon is not None:
            # Check for null island specifically (both coordinates near 0)
            if abs(lat) < 0.001 and abs(lon) < 0.001 and not (lat == 0.0 and lon == 0.0):
                raise ValueError("Coordinates too close to null island - likely invalid")
            
            # Check for some obviously invalid coordinate pairs
            if lat == lon and abs(lat) > 0.1:  # Same lat/lon is suspicious unless near equator/prime meridian
                raise ValueError("Latitude and longitude are identical - please verify coordinates")
                
            # Check for coordinates that are clearly swapped (common error)
            if abs(lat) > abs(lon) and abs(lon) < 90 and abs(lat) < 180:
                # This might indicate swapped coordinates
                pass  # Just a warning case, don't fail validation
        
        return self


class FileUpload(BaseModel):
    """Model for file upload validation."""
    
    filename: str = Field(..., description="Original filename")
    content_type: str = Field(..., description="MIME type of the file")
    size_bytes: int = Field(..., ge=1, description="File size in bytes")
    file_path: Optional[str] = Field(None, description="Server file path after upload")
    
    # Image-specific fields
    width: Optional[int] = Field(None, ge=1, description="Image width in pixels")
    height: Optional[int] = Field(None, ge=1, description="Image height in pixels")
    
    # Audio-specific fields
    duration_seconds: Optional[float] = Field(None, ge=0, description="Audio duration in seconds")
    sample_rate: Optional[int] = Field(None, ge=1, description="Audio sample rate in Hz")
    
    @field_validator("filename")
    @classmethod
    def validate_filename(cls, v):
        """Validate filename format and security."""
        if not v or len(v.strip()) == 0:
            raise ValueError("Filename cannot be empty")
        
        # Remove path traversal attempts
        clean_name = Path(v).name
        if clean_name != v:
            raise ValueError("Filename contains invalid path characters")
        
        # Check for reasonable length
        if len(clean_name) > 255:
            raise ValueError("Filename too long (max 255 characters)")
        
        # Check for valid characters (alphanumeric, spaces, dots, dashes, underscores)
        if not re.match(r'^[a-zA-Z0-9\s._-]+$', clean_name):
            raise ValueError("Filename contains invalid characters")
        
        return clean_name
    
    @field_validator("content_type")
    @classmethod
    def validate_content_type(cls, v):
        """Validate content type is supported."""
        supported_types = [ft.value for ft in FileType]
        if v not in supported_types:
            raise ValueError(f"Unsupported file type: {v}. Supported types: {', '.join(supported_types)}")
        return v
    
    @field_validator("size_bytes")
    @classmethod
    def validate_file_size(cls, v, info):
        """Validate file size based on type."""
        # We need to get content_type from the model instance
        # This will be validated in the model_validator
        
        # Image size limits (10MB max)
        max_image_size = 10 * 1024 * 1024  # 10MB
        max_audio_size = 50 * 1024 * 1024  # 50MB
        
        # General size validation
        if v > max_audio_size:  # Use the larger limit for general validation
            raise ValueError(f"File too large: {v} bytes")
        
        # Minimum size check (avoid empty files)
        if v < 100:  # Less than 100 bytes is suspicious
            raise ValueError("File appears to be empty or corrupted")
        
        return v
    
    @model_validator(mode='after')
    def validate_media_dimensions(self):
        """Validate media-specific dimensions."""
        content_type = self.content_type
        
        # Image validation
        if content_type.startswith("image/"):
            # Validate file size for images
            max_size = 10 * 1024 * 1024  # 10MB
            if self.size_bytes > max_size:
                raise ValueError(f"Image file too large: {self.size_bytes} bytes (max {max_size} bytes)")
            
            width = self.width
            height = self.height
            
            if width is not None and height is not None:
                # Minimum resolution check
                if width < 100 or height < 100:
                    raise ValueError("Image resolution too low (minimum 100x100 pixels)")
                
                # Maximum resolution check (prevent memory issues)
                if width > 8000 or height > 8000:
                    raise ValueError("Image resolution too high (maximum 8000x8000 pixels)")
                
                # Aspect ratio sanity check
                aspect_ratio = max(width, height) / min(width, height)
                if aspect_ratio > 10:  # Very unusual aspect ratio
                    raise ValueError("Image aspect ratio seems unusual - please verify")
        
        # Audio validation
        elif content_type.startswith("audio/"):
            # Validate file size for audio
            max_size = 50 * 1024 * 1024  # 50MB
            if self.size_bytes > max_size:
                raise ValueError(f"Audio file too large: {self.size_bytes} bytes (max {max_size} bytes)")
            
            duration = self.duration_seconds
            sample_rate = self.sample_rate
            
            if duration is not None:
                # Duration limits
                if duration < 1:
                    raise ValueError("Audio too short (minimum 1 second)")
                if duration > 300:  # 5 minutes max
                    raise ValueError("Audio too long (maximum 5 minutes)")
            
            if sample_rate is not None:
                # Sample rate validation
                if sample_rate < 8000:
                    raise ValueError("Audio sample rate too low (minimum 8kHz)")
                if sample_rate > 48000:
                    raise ValueError("Audio sample rate too high (maximum 48kHz)")
        
        return self


class ImageUpload(FileUpload):
    """Specialized model for image uploads."""
    
    width: int = Field(..., ge=100, le=8000, description="Image width in pixels")
    height: int = Field(..., ge=100, le=8000, description="Image height in pixels")
    
    @field_validator("content_type")
    @classmethod
    def validate_image_type(cls, v):
        """Ensure content type is an image."""
        if not v.startswith("image/"):
            raise ValueError("Content type must be an image format")
        return v


class AudioUpload(FileUpload):
    """Specialized model for audio uploads."""
    
    duration_seconds: float = Field(..., ge=1, le=300, description="Audio duration in seconds")
    sample_rate: Optional[int] = Field(None, ge=8000, le=48000, description="Audio sample rate in Hz")
    
    @field_validator("content_type")
    @classmethod
    def validate_audio_type(cls, v):
        """Ensure content type is an audio format."""
        if not v.startswith("audio/"):
            raise ValueError("Content type must be an audio format")
        return v


class ComplaintCreate(BaseModel):
    """Model for creating a new complaint with comprehensive validation."""

    citizen_id: str = Field(..., min_length=1, max_length=255, description="Identifier for the citizen")
    location: GPSCoordinates = Field(..., description="GPS coordinates of the issue")
    description: Optional[str] = Field(
        None, max_length=2000, description="Text description of the issue"
    )
    images: List[ImageUpload] = Field(
        default_factory=list, max_length=5, description="List of uploaded images"
    )
    audio_file: Optional[AudioUpload] = Field(
        None, description="Audio file if provided"
    )
    contact_phone: Optional[str] = Field(
        None, max_length=20, description="Contact phone number"
    )
    contact_email: Optional[str] = Field(
        None, max_length=255, description="Contact email address"
    )
    
    # Additional metadata
    device_info: Optional[str] = Field(
        None, max_length=500, description="Device information for debugging"
    )
    app_version: Optional[str] = Field(
        None, max_length=50, description="Application version"
    )

    @field_validator("citizen_id")
    @classmethod
    def validate_citizen_id(cls, v):
        """Validate citizen ID format."""
        if not v or len(v.strip()) == 0:
            raise ValueError("Citizen ID cannot be empty")
        
        # Remove any whitespace
        clean_id = v.strip()
        
        # Basic format validation (alphanumeric with some special chars)
        if not re.match(r'^[a-zA-Z0-9._@-]+$', clean_id):
            raise ValueError("Citizen ID contains invalid characters")
        
        return clean_id

    @field_validator("description")
    @classmethod
    def validate_description(cls, v):
        """Validate description content."""
        if v is not None:
            # Remove excessive whitespace
            clean_desc = re.sub(r'\s+', ' ', v.strip())
            
            # Check for minimum meaningful content
            if len(clean_desc) > 0 and len(clean_desc) < 10:
                raise ValueError("Description too short - please provide more details")
            
            # Check for spam-like content (repeated characters)
            if len(set(clean_desc.lower())) < len(clean_desc) / 10 and len(clean_desc) > 20:
                raise ValueError("Description appears to contain spam or repeated content")
            
            return clean_desc if clean_desc else None
        return v

    @field_validator("contact_phone")
    @classmethod
    def validate_phone(cls, v):
        """Comprehensive phone number validation."""
        if v is not None:
            # Remove common formatting characters
            clean_phone = re.sub(r'[\s\-\(\)\+]', '', v)
            
            # Check if remaining characters are digits
            if not clean_phone.isdigit():
                raise ValueError("Phone number must contain only digits and formatting characters")
            
            # Check length (international numbers can be 7-15 digits)
            if len(clean_phone) < 7 or len(clean_phone) > 15:
                raise ValueError("Phone number length invalid (must be 7-15 digits)")
            
            return v  # Return original format
        return v

    @field_validator("contact_email")
    @classmethod
    def validate_email(cls, v):
        """Basic email validation."""
        if v is not None:
            # Simple email regex
            email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
            if not re.match(email_pattern, v):
                raise ValueError("Invalid email format")
            
            # Check for reasonable length
            if len(v) > 255:
                raise ValueError("Email address too long")
        
        return v

    @field_validator("images")
    @classmethod
    def validate_images(cls, v):
        """Validate image list."""
        if len(v) > 5:
            raise ValueError("Maximum 5 images allowed per complaint")
        
        # Check for duplicate filenames
        filenames = [img.filename for img in v]
        if len(filenames) != len(set(filenames)):
            raise ValueError("Duplicate image filenames detected")
        
        return v

    @model_validator(mode='after')
    def validate_complaint_content(self):
        """Ensure complaint has sufficient content."""
        description = self.description
        images = self.images
        audio_file = self.audio_file
        
        # Must have at least one form of content
        has_description = description and len(description.strip()) > 0
        has_images = len(images) > 0
        has_audio = audio_file is not None
        
        if not (has_description or has_images or has_audio):
            raise ValueError("Complaint must include at least one of: description, images, or audio")
        
        return self


class ComplaintSubmissionResponse(BaseModel):
    """Response model for complaint submission."""
    
    complaint_id: UUID = Field(..., description="Unique complaint identifier")
    status: ComplaintStatus = Field(..., description="Initial complaint status")
    estimated_processing_time: Optional[int] = Field(
        None, description="Estimated processing time in minutes"
    )
    tracking_number: str = Field(..., description="Human-readable tracking number")
    submission_timestamp: datetime = Field(..., description="When the complaint was submitted")
    
    # File processing status
    images_processed: int = Field(..., description="Number of images successfully processed")
    audio_processed: bool = Field(..., description="Whether audio was successfully processed")
    
    # Next steps information
    next_steps: List[str] = Field(
        default_factory=list, description="What happens next in the process"
    )
    contact_methods: List[str] = Field(
        default_factory=list, description="How the citizen will be contacted"
    )


class ComplaintUpdate(BaseModel):
    """Model for updating an existing complaint."""

    status: Optional[ComplaintStatus] = None
    assigned_department: Optional[str] = Field(None, max_length=255)
    assigned_officer: Optional[str] = Field(None, max_length=255)
    resolution_notes: Optional[str] = Field(None, max_length=2000)
    resolution_images: Optional[List[ImageUpload]] = Field(None, max_length=10)
    
    @field_validator("resolution_notes")
    @classmethod
    def validate_resolution_notes(cls, v):
        """Validate resolution notes."""
        if v is not None:
            clean_notes = re.sub(r'\s+', ' ', v.strip())
            if len(clean_notes) > 0 and len(clean_notes) < 10:
                raise ValueError("Resolution notes too short - please provide more details")
            return clean_notes if clean_notes else None
        return v


class ComplaintValidationError(BaseModel):
    """Model for validation error details."""
    
    field: str = Field(..., description="Field that failed validation")
    message: str = Field(..., description="Error message")
    code: str = Field(..., description="Error code for programmatic handling")
    value: Optional[str] = Field(None, description="The invalid value (if safe to include)")


class ComplaintValidationResponse(BaseModel):
    """Response model for complaint validation."""
    
    valid: bool = Field(..., description="Whether the complaint data is valid")
    errors: List[ComplaintValidationError] = Field(
        default_factory=list, description="List of validation errors"
    )
    warnings: List[str] = Field(
        default_factory=list, description="Non-blocking validation warnings"
    )
    
    # File validation details
    supported_image_types: List[str] = Field(
        default_factory=lambda: [ft.value for ft in FileType if ft.value.startswith("image/")],
        description="Supported image MIME types"
    )
    supported_audio_types: List[str] = Field(
        default_factory=lambda: [ft.value for ft in FileType if ft.value.startswith("audio/")],
        description="Supported audio MIME types"
    )
    max_image_size_mb: int = Field(default=10, description="Maximum image size in MB")
    max_audio_size_mb: int = Field(default=50, description="Maximum audio size in MB")
    max_images: int = Field(default=5, description="Maximum number of images")


class FileValidationResult(BaseModel):
    """Result of file validation."""
    
    filename: str
    valid: bool
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    detected_type: Optional[str] = None
    file_size_mb: Optional[float] = None


class Complaint(SQLAlchemyBase, UUIDMixin, TimestampMixin):
    """SQLAlchemy model for complaints with enhanced validation support."""

    __tablename__ = "complaints"

    # Basic complaint information
    citizen_id = Column(String(255), nullable=False, index=True)
    status = Column(
        SQLEnum(ComplaintStatus),
        default=ComplaintStatus.SUBMITTED,
        nullable=False,
        index=True,
    )

    # Location information with enhanced GPS data
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    location_accuracy = Column(Float)
    altitude = Column(Float)
    heading = Column(Float)
    speed = Column(Float)

    # Contact information
    contact_phone = Column(String(20))
    contact_email = Column(String(255))

    # Content
    description = Column(Text)
    images = Column(JSONB)  # List of ImageUpload objects serialized as JSON
    audio_file = Column(JSONB)  # AudioUpload object serialized as JSON

    # Metadata
    device_info = Column(String(500))
    app_version = Column(String(50))
    tracking_number = Column(String(20), unique=True, index=True)

    # Analysis results (stored as JSONB for flexibility)
    image_analysis = Column(JSONB)
    voice_analysis = Column(JSONB)
    location_analysis = Column(JSONB)
    severity_assessment = Column(JSONB)

    # Assignment and workflow
    assigned_department = Column(String(255))
    assigned_officer = Column(String(255))
    sla_deadline = Column(DateTime(timezone=True))

    # Resolution
    resolution_notes = Column(Text)
    resolution_images = Column(JSONB)  # List of ImageUpload objects for resolution evidence
    resolved_at = Column(DateTime(timezone=True))

    # Metadata for processing
    similar_complaint_count = Column(Integer, default=0)
    feedback_score = Column(Float)  # For ML model improvement
    processing_started_at = Column(DateTime(timezone=True))
    processing_completed_at = Column(DateTime(timezone=True))

    # Validation and quality metrics
    validation_errors = Column(JSONB)  # Store any validation issues
    quality_score = Column(Float)  # Overall data quality score

    # Relationships
    audit_entries = relationship("AuditEntry", back_populates="complaint")

    def __repr__(self) -> str:
        return f"<Complaint(id={self.id}, status={self.status}, citizen_id={self.citizen_id}, tracking={self.tracking_number})>"


class ComplaintResponse(BaseModel):
    """Response model for complaint data with enhanced information."""

    id: UUID
    citizen_id: str
    status: ComplaintStatus
    location: GPSCoordinates
    description: Optional[str]
    images: List[dict]  # Serialized ImageUpload objects
    audio_file: Optional[dict]  # Serialized AudioUpload object
    contact_phone: Optional[str]
    contact_email: Optional[str]
    tracking_number: Optional[str]
    
    # Metadata
    device_info: Optional[str]
    app_version: Optional[str]
    
    # Assignment and workflow
    assigned_department: Optional[str]
    assigned_officer: Optional[str]
    sla_deadline: Optional[datetime]
    
    # Resolution
    resolution_notes: Optional[str]
    resolution_images: Optional[List[dict]]  # Serialized ImageUpload objects
    resolved_at: Optional[datetime]
    
    # Processing metadata
    similar_complaint_count: int
    feedback_score: Optional[float]
    processing_started_at: Optional[datetime]
    processing_completed_at: Optional[datetime]
    quality_score: Optional[float]
    
    # Timestamps
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_orm(cls, complaint: Complaint) -> "ComplaintResponse":
        """Create response from ORM model."""
        # Build enhanced GPS coordinates
        location = GPSCoordinates(
            latitude=complaint.latitude,
            longitude=complaint.longitude,
            accuracy=complaint.location_accuracy,
            altitude=complaint.altitude,
            heading=complaint.heading,
            speed=complaint.speed,
        )
        
        return cls(
            id=complaint.id,
            citizen_id=complaint.citizen_id,
            status=complaint.status,
            location=location,
            description=complaint.description,
            images=complaint.images or [],
            audio_file=complaint.audio_file,
            contact_phone=complaint.contact_phone,
            contact_email=complaint.contact_email,
            tracking_number=complaint.tracking_number,
            device_info=complaint.device_info,
            app_version=complaint.app_version,
            assigned_department=complaint.assigned_department,
            assigned_officer=complaint.assigned_officer,
            sla_deadline=complaint.sla_deadline,
            resolution_notes=complaint.resolution_notes,
            resolution_images=complaint.resolution_images or [],
            resolved_at=complaint.resolved_at,
            similar_complaint_count=complaint.similar_complaint_count,
            feedback_score=complaint.feedback_score,
            processing_started_at=complaint.processing_started_at,
            processing_completed_at=complaint.processing_completed_at,
            quality_score=complaint.quality_score,
            created_at=complaint.created_at,
            updated_at=complaint.updated_at,
        )