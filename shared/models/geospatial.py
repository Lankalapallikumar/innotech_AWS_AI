"""
Geospatial data models for location analysis.
"""

from datetime import datetime
from enum import Enum
from typing import List, Optional, Tuple

from pydantic import BaseModel, Field
from sqlalchemy import Column, DateTime, Float, Integer, String, Text, Boolean
from sqlalchemy.dialects.postgresql import ARRAY

from .base import SQLAlchemyBase


class AreaType(str, Enum):
    """Types of geographic areas."""
    RESIDENTIAL = "residential"
    COMMERCIAL = "commercial"
    INDUSTRIAL = "industrial"
    SCHOOL_ZONE = "school_zone"
    HOSPITAL_ZONE = "hospital_zone"
    GOVERNMENT = "government"
    PARK = "park"
    TRANSPORT_HUB = "transport_hub"


class RiskLevel(str, Enum):
    """Risk levels for location assessment."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class InfrastructureType(str, Enum):
    """Types of critical infrastructure."""
    HOSPITAL = "hospital"
    SCHOOL = "school"
    FIRE_STATION = "fire_station"
    POLICE_STATION = "police_station"
    POWER_PLANT = "power_plant"
    WATER_TREATMENT = "water_treatment"
    BRIDGE = "bridge"
    MAIN_ROAD = "main_road"
    RAILWAY = "railway"
    AIRPORT = "airport"


class GPSCoordinates(BaseModel):
    """GPS coordinates model."""
    latitude: float = Field(..., ge=-90, le=90, description="Latitude in decimal degrees")
    longitude: float = Field(..., ge=-180, le=180, description="Longitude in decimal degrees")
    accuracy: Optional[float] = Field(None, ge=0, description="GPS accuracy in meters")


class GeospatialSensitiveArea(SQLAlchemyBase):
    """Database model for sensitive areas."""
    __tablename__ = "geospatial_sensitive_areas"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    area_type = Column(String(50), nullable=False)
    center_latitude = Column(Float, nullable=False)
    center_longitude = Column(Float, nullable=False)
    radius_meters = Column(Float, nullable=False)
    risk_multiplier = Column(Float, default=1.0)
    population_density = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class CriticalInfrastructure(SQLAlchemyBase):
    """Database model for critical infrastructure."""
    __tablename__ = "critical_infrastructure"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    infrastructure_type = Column(String(50), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    impact_radius_meters = Column(Float, nullable=False)
    risk_multiplier = Column(Float, default=1.5)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class LocationAnalysisRequest(BaseModel):
    """Request model for location analysis."""
    coordinates: GPSCoordinates
    complaint_id: str


class LocationAnalysisResult(BaseModel):
    """Result model for location analysis."""
    complaint_id: str
    coordinates: GPSCoordinates
    risk_level: RiskLevel
    area_type: AreaType
    population_density: int
    sensitive_areas: List[str] = Field(default_factory=list)
    critical_infrastructure: List[str] = Field(default_factory=list)
    risk_factors: List[str] = Field(default_factory=list)
    risk_score: float = Field(..., ge=0, le=10)
    confidence: float = Field(..., ge=0, le=1)
    analysis_timestamp: datetime
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class GeospatialQuery(BaseModel):
    """Model for geospatial queries."""
    center_latitude: float
    center_longitude: float
    radius_meters: float
    area_types: Optional[List[AreaType]] = None
    infrastructure_types: Optional[List[InfrastructureType]] = None