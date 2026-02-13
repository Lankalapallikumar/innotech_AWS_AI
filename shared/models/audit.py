"""
Audit trail models for the Urban Civic Issue Prioritization System.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import Field
from sqlalchemy import Column, DateTime, Enum as SQLEnum, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID as PostgresUUID
from sqlalchemy.orm import relationship

from .base import BaseModel, SQLAlchemyBase, TimestampMixin, UUIDMixin


class AuditAction(str, Enum):
    """Types of actions that can be audited."""

    # Complaint lifecycle
    COMPLAINT_SUBMITTED = "complaint_submitted"
    COMPLAINT_UPDATED = "complaint_updated"
    COMPLAINT_ASSIGNED = "complaint_assigned"
    COMPLAINT_RESOLVED = "complaint_resolved"
    COMPLAINT_CLOSED = "complaint_closed"

    # Analysis actions
    IMAGE_ANALYZED = "image_analyzed"
    VOICE_PROCESSED = "voice_processed"
    LOCATION_ANALYZED = "location_analyzed"
    SEVERITY_CALCULATED = "severity_calculated"

    # System actions
    ESCALATION_TRIGGERED = "escalation_triggered"
    NOTIFICATION_SENT = "notification_sent"
    INTEGRATION_CALLED = "integration_called"

    # Administrative actions
    MANUAL_REVIEW_REQUESTED = "manual_review_requested"
    MANUAL_OVERRIDE = "manual_override"
    FEEDBACK_RECORDED = "feedback_recorded"

    # Security actions
    ACCESS_GRANTED = "access_granted"
    ACCESS_DENIED = "access_denied"
    SUSPICIOUS_ACTIVITY = "suspicious_activity"


class ActorType(str, Enum):
    """Types of actors that can perform actions."""

    SYSTEM = "system"
    CITIZEN = "citizen"
    OFFICER = "officer"
    ADMIN = "admin"
    API = "api"


class AuditEntry(SQLAlchemyBase, UUIDMixin, TimestampMixin):
    """SQLAlchemy model for audit trail entries."""

    __tablename__ = "audit_entries"

    # Related complaint
    complaint_id = Column(
        PostgresUUID(as_uuid=True),
        ForeignKey("complaints.id"),
        nullable=False,
        index=True,
    )

    # Action details
    action = Column(SQLEnum(AuditAction), nullable=False, index=True)
    actor_type = Column(SQLEnum(ActorType), nullable=False)
    actor_id = Column(String(255), nullable=False, index=True)

    # Context and details
    description = Column(Text, nullable=False)
    details = Column(JSONB)  # Additional structured data
    reasoning = Column(Text)  # AI reasoning or human justification

    # Request context
    ip_address = Column(String(45))  # IPv6 compatible
    user_agent = Column(String(500))
    session_id = Column(String(255))

    # Performance metrics
    processing_time_ms = Column(String(50))  # For system actions

    # Relationships
    complaint = relationship("Complaint", back_populates="audit_entries")

    def __repr__(self) -> str:
        return f"<AuditEntry(id={self.id}, action={self.action}, complaint_id={self.complaint_id})>"


class AuditEntryCreate(BaseModel):
    """Model for creating audit entries."""

    complaint_id: UUID
    action: AuditAction
    actor_type: ActorType
    actor_id: str
    description: str
    details: Optional[Dict[str, Any]] = None
    reasoning: Optional[str] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    session_id: Optional[str] = None
    processing_time_ms: Optional[int] = None


class AuditEntryResponse(BaseModel):
    """Response model for audit entries."""

    id: UUID
    complaint_id: UUID
    action: AuditAction
    actor_type: ActorType
    actor_id: str
    description: str
    details: Optional[Dict[str, Any]]
    reasoning: Optional[str]
    ip_address: Optional[str]
    user_agent: Optional[str]
    session_id: Optional[str]
    processing_time_ms: Optional[int]
    created_at: datetime

    @classmethod
    def from_orm(cls, audit_entry: AuditEntry) -> "AuditEntryResponse":
        """Create response from ORM model."""
        return cls(
            id=audit_entry.id,
            complaint_id=audit_entry.complaint_id,
            action=audit_entry.action,
            actor_type=audit_entry.actor_type,
            actor_id=audit_entry.actor_id,
            description=audit_entry.description,
            details=audit_entry.details,
            reasoning=audit_entry.reasoning,
            ip_address=audit_entry.ip_address,
            user_agent=audit_entry.user_agent,
            session_id=audit_entry.session_id,
            processing_time_ms=audit_entry.processing_time_ms,
            created_at=audit_entry.created_at,
        )


class TransparencyReport(BaseModel):
    """Transparency report for a complaint showing all decisions and reasoning."""

    complaint_id: UUID
    citizen_id: str
    status: str
    submitted_at: datetime
    
    # Analysis summary
    issue_type: Optional[str] = None
    damage_level: Optional[str] = None
    urgency_level: Optional[str] = None
    risk_level: Optional[str] = None
    final_severity: Optional[str] = None
    
    # Decision reasoning
    severity_reasoning: Optional[str] = None
    contributing_factors: Optional[List[Dict[str, Any]]] = None
    
    # Workflow information
    assigned_department: Optional[str] = None
    assigned_officer: Optional[str] = None
    sla_deadline: Optional[datetime] = None
    
    # Resolution information
    resolved_at: Optional[datetime] = None
    resolution_notes: Optional[str] = None
    
    # Complete audit trail
    audit_trail: List[AuditEntryResponse] = Field(
        default_factory=list, description="Complete audit trail"
    )
    
    # Performance metrics
    total_processing_time_ms: Optional[int] = None
    analysis_breakdown: Optional[Dict[str, int]] = None


class AuditQuery(BaseModel):
    """Query parameters for audit trail searches."""

    complaint_id: Optional[UUID] = None
    action: Optional[AuditAction] = None
    actor_type: Optional[ActorType] = None
    actor_id: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    ip_address: Optional[str] = None