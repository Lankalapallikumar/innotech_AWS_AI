"""
Data models for the Urban Civic Issue Prioritization System.
"""

# Base models
from .base import (
    BaseModel,
    BaseResponse,
    HealthCheckResponse,
    PaginatedResponse,
    PaginationParams,
    SQLAlchemyBase,
    TimestampMixin,
    UUIDMixin,
)

# Complaint models
from .complaint import (
    Complaint,
    ComplaintCreate,
    ComplaintResponse,
    ComplaintStatus,
    ComplaintUpdate,
    GPSCoordinates,
)

# Municipality models
from .municipality import (
    Department,
    DepartmentResponse,
    DepartmentType,
    Municipality,
    MunicipalityResponse,
    Officer,
    OfficerResponse,
    OfficerRole,
    SensitiveArea,
    SensitiveAreaResponse,
    SensitiveAreaType,
)

# Analysis models
from .analysis import (
    AnalysisStatus,
    AreaType,
    AudioQuality,
    BoundingBox,
    Classification,
    DamageLevel,
    Factor,
    ImageAnalysisResult,
    Infrastructure,
    IssueType,
    LocationAnalysisResult,
    RiskLevel,
    SensitiveArea as AnalysisSensitiveArea,
    SeverityAssessment,
    SeverityLevel,
    UrgencyLevel,
    VoiceAnalysisResult,
)

# Audit models
from .audit import (
    ActorType,
    AuditAction,
    AuditEntry,
    AuditEntryCreate,
    AuditEntryResponse,
    AuditQuery,
    TransparencyReport,
)

# Geospatial models
from .geospatial import (
    CriticalInfrastructure,
    GeospatialQuery,
    GPSCoordinates as GeospatialGPSCoordinates,
    InfrastructureType,
    LocationAnalysisRequest,
    LocationAnalysisResult as GeospatialLocationAnalysisResult,
    GeospatialSensitiveArea,
)

__all__ = [
    # Base models
    "BaseModel",
    "BaseResponse", 
    "HealthCheckResponse",
    "PaginatedResponse",
    "PaginationParams",
    "SQLAlchemyBase",
    "TimestampMixin",
    "UUIDMixin",
    
    # Complaint models
    "Complaint",
    "ComplaintCreate",
    "ComplaintResponse",
    "ComplaintStatus",
    "ComplaintUpdate",
    "GPSCoordinates",
    
    # Municipality models
    "Department",
    "DepartmentResponse",
    "DepartmentType",
    "Municipality",
    "MunicipalityResponse",
    "Officer",
    "OfficerResponse",
    "OfficerRole",
    "SensitiveArea",
    "SensitiveAreaResponse",
    "SensitiveAreaType",
    
    # Analysis models
    "AnalysisStatus",
    "AreaType",
    "AudioQuality",
    "BoundingBox",
    "Classification",
    "DamageLevel",
    "Factor",
    "ImageAnalysisResult",
    "Infrastructure",
    "IssueType",
    "LocationAnalysisResult",
    "RiskLevel",
    "AnalysisSensitiveArea",
    "SeverityAssessment",
    "SeverityLevel",
    "UrgencyLevel",
    "VoiceAnalysisResult",
    
    # Audit models
    "ActorType",
    "AuditAction",
    "AuditEntry",
    "AuditEntryCreate",
    "AuditEntryResponse",
    "AuditQuery",
    "TransparencyReport",
    
    # Geospatial models
    "CriticalInfrastructure",
    "GeospatialQuery",
    "GeospatialGPSCoordinates",
    "InfrastructureType",
    "LocationAnalysisRequest",
    "GeospatialLocationAnalysisResult",
    "GeospatialSensitiveArea",
]