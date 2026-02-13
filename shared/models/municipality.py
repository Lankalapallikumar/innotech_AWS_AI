"""
Municipality and organizational models for the Urban Civic Issue Prioritization System.
"""

from enum import Enum
from typing import List, Optional
from uuid import UUID

from pydantic import Field
from sqlalchemy import Column, Float, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID as PostgresUUID
from sqlalchemy.orm import relationship

from .base import BaseModel, SQLAlchemyBase, TimestampMixin, UUIDMixin


class DepartmentType(str, Enum):
    """Types of municipal departments."""

    PUBLIC_WORKS = "public_works"
    SANITATION = "sanitation"
    WATER_UTILITIES = "water_utilities"
    ELECTRICAL = "electrical"
    TRANSPORTATION = "transportation"
    PARKS_RECREATION = "parks_recreation"
    EMERGENCY_SERVICES = "emergency_services"
    ADMINISTRATION = "administration"
    OTHER = "other"


class OfficerRole(str, Enum):
    """Roles of municipal officers."""

    SUPERVISOR = "supervisor"
    INSPECTOR = "inspector"
    TECHNICIAN = "technician"
    COORDINATOR = "coordinator"
    MANAGER = "manager"
    DIRECTOR = "director"


class SensitiveAreaType(str, Enum):
    """Types of sensitive areas."""

    SCHOOL = "school"
    HOSPITAL = "hospital"
    ELDERLY_CARE = "elderly_care"
    GOVERNMENT_BUILDING = "government_building"
    RELIGIOUS_SITE = "religious_site"
    CULTURAL_SITE = "cultural_site"
    TRANSPORTATION_HUB = "transportation_hub"
    COMMERCIAL_CENTER = "commercial_center"
    RESIDENTIAL_COMPLEX = "residential_complex"
    INDUSTRIAL_ZONE = "industrial_zone"


class Municipality(SQLAlchemyBase, UUIDMixin, TimestampMixin):
    """SQLAlchemy model for municipalities."""

    __tablename__ = "municipalities"

    name = Column(String(255), nullable=False, unique=True)
    code = Column(String(10), nullable=False, unique=True)
    
    # Geographic boundaries (stored as GeoJSON)
    boundaries = Column(JSONB, nullable=False)
    
    # Contact information
    contact_email = Column(String(255))
    contact_phone = Column(String(20))
    website = Column(String(500))
    
    # Configuration
    timezone = Column(String(50), default="UTC")
    default_sla_hours = Column(Float, default=72.0)
    
    # Escalation rules (stored as JSON for flexibility)
    escalation_rules = Column(JSONB)
    
    # Relationships
    departments = relationship("Department", back_populates="municipality")
    sensitive_areas = relationship("SensitiveArea", back_populates="municipality")

    def __repr__(self) -> str:
        return f"<Municipality(id={self.id}, name={self.name}, code={self.code})>"


class Department(SQLAlchemyBase, UUIDMixin, TimestampMixin):
    """SQLAlchemy model for municipal departments."""

    __tablename__ = "departments"

    municipality_id = Column(
        PostgresUUID(as_uuid=True),
        ForeignKey("municipalities.id"),
        nullable=False,
    )
    
    name = Column(String(255), nullable=False)
    type = Column(String(50), nullable=False)  # DepartmentType enum
    description = Column(Text)
    
    # Contact information
    contact_email = Column(String(255))
    contact_phone = Column(String(20))
    
    # Operational parameters
    max_concurrent_complaints = Column(Float, default=50)
    average_resolution_hours = Column(Float, default=48.0)
    
    # Issue type handling (JSON array of issue types this department handles)
    handled_issue_types = Column(JSONB)
    
    # Relationships
    municipality = relationship("Municipality", back_populates="departments")
    officers = relationship("Officer", back_populates="department")

    def __repr__(self) -> str:
        return f"<Department(id={self.id}, name={self.name}, type={self.type})>"


class Officer(SQLAlchemyBase, UUIDMixin, TimestampMixin):
    """SQLAlchemy model for municipal officers."""

    __tablename__ = "officers"

    department_id = Column(
        PostgresUUID(as_uuid=True),
        ForeignKey("departments.id"),
        nullable=False,
    )
    
    # Personal information
    employee_id = Column(String(50), nullable=False, unique=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(255), nullable=False, unique=True)
    phone = Column(String(20))
    
    # Role and permissions
    role = Column(String(50), nullable=False)  # OfficerRole enum
    is_active = Column(String(10), default="true")  # Boolean as string for consistency
    
    # Workload management
    max_concurrent_assignments = Column(Float, default=10)
    current_assignment_count = Column(Float, default=0)
    
    # Specializations (JSON array of issue types officer specializes in)
    specializations = Column(JSONB)
    
    # Relationships
    department = relationship("Department", back_populates="officers")

    def __repr__(self) -> str:
        return f"<Officer(id={self.id}, name={self.first_name} {self.last_name}, role={self.role})>"


class SensitiveArea(SQLAlchemyBase, UUIDMixin, TimestampMixin):
    """SQLAlchemy model for sensitive areas within municipalities."""

    __tablename__ = "sensitive_areas"

    municipality_id = Column(
        PostgresUUID(as_uuid=True),
        ForeignKey("municipalities.id"),
        nullable=False,
    )
    
    name = Column(String(255), nullable=False)
    type = Column(String(50), nullable=False)  # SensitiveAreaType enum
    description = Column(Text)
    
    # Geographic information
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    radius_meters = Column(Float, default=100.0)  # Influence radius
    
    # Risk assessment
    risk_multiplier = Column(Float, default=1.5)  # How much this area increases risk
    
    # Operational information
    operating_hours = Column(String(100))  # e.g., "08:00-17:00" or "24/7"
    contact_info = Column(JSONB)  # Contact information for the facility
    
    # Relationships
    municipality = relationship("Municipality", back_populates="sensitive_areas")

    def __repr__(self) -> str:
        return f"<SensitiveArea(id={self.id}, name={self.name}, type={self.type})>"


# Pydantic response models
class MunicipalityResponse(BaseModel):
    """Response model for municipality data."""

    id: UUID
    name: str
    code: str
    contact_email: Optional[str]
    contact_phone: Optional[str]
    website: Optional[str]
    timezone: str
    default_sla_hours: float

    @classmethod
    def from_orm(cls, municipality: Municipality) -> "MunicipalityResponse":
        """Create response from ORM model."""
        return cls(
            id=municipality.id,
            name=municipality.name,
            code=municipality.code,
            contact_email=municipality.contact_email,
            contact_phone=municipality.contact_phone,
            website=municipality.website,
            timezone=municipality.timezone,
            default_sla_hours=municipality.default_sla_hours,
        )


class DepartmentResponse(BaseModel):
    """Response model for department data."""

    id: UUID
    municipality_id: UUID
    name: str
    type: str
    description: Optional[str]
    contact_email: Optional[str]
    contact_phone: Optional[str]
    max_concurrent_complaints: float
    average_resolution_hours: float
    handled_issue_types: List[str]

    @classmethod
    def from_orm(cls, department: Department) -> "DepartmentResponse":
        """Create response from ORM model."""
        return cls(
            id=department.id,
            municipality_id=department.municipality_id,
            name=department.name,
            type=department.type,
            description=department.description,
            contact_email=department.contact_email,
            contact_phone=department.contact_phone,
            max_concurrent_complaints=department.max_concurrent_complaints,
            average_resolution_hours=department.average_resolution_hours,
            handled_issue_types=department.handled_issue_types or [],
        )


class OfficerResponse(BaseModel):
    """Response model for officer data."""

    id: UUID
    department_id: UUID
    employee_id: str
    first_name: str
    last_name: str
    email: str
    phone: Optional[str]
    role: str
    is_active: bool
    max_concurrent_assignments: float
    current_assignment_count: float
    specializations: List[str]

    @classmethod
    def from_orm(cls, officer: Officer) -> "OfficerResponse":
        """Create response from ORM model."""
        return cls(
            id=officer.id,
            department_id=officer.department_id,
            employee_id=officer.employee_id,
            first_name=officer.first_name,
            last_name=officer.last_name,
            email=officer.email,
            phone=officer.phone,
            role=officer.role,
            is_active=officer.is_active == "true",
            max_concurrent_assignments=officer.max_concurrent_assignments,
            current_assignment_count=officer.current_assignment_count,
            specializations=officer.specializations or [],
        )


class SensitiveAreaResponse(BaseModel):
    """Response model for sensitive area data."""

    id: UUID
    municipality_id: UUID
    name: str
    type: str
    description: Optional[str]
    latitude: float
    longitude: float
    radius_meters: float
    risk_multiplier: float
    operating_hours: Optional[str]

    @classmethod
    def from_orm(cls, area: SensitiveArea) -> "SensitiveAreaResponse":
        """Create response from ORM model."""
        return cls(
            id=area.id,
            municipality_id=area.municipality_id,
            name=area.name,
            type=area.type,
            description=area.description,
            latitude=area.latitude,
            longitude=area.longitude,
            radius_meters=area.radius_meters,
            risk_multiplier=area.risk_multiplier,
            operating_hours=area.operating_hours,
        )