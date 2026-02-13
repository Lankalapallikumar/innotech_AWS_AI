"""
Analysis result models for the Urban Civic Issue Prioritization System.
"""

from enum import Enum
from typing import Dict, List, Optional

from pydantic import Field

from .base import BaseModel


class IssueType(str, Enum):
    """Types of civic issues that can be identified."""

    ROADS = "roads"
    GARBAGE = "garbage"
    WATER_LEAKAGE = "water_leakage"
    STREETLIGHTS = "streetlights"
    DRAINAGE = "drainage"
    OTHER = "other"


class DamageLevel(str, Enum):
    """Visual damage assessment levels."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class UrgencyLevel(str, Enum):
    """Urgency levels extracted from voice analysis."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class RiskLevel(str, Enum):
    """Location-based risk assessment levels."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class SeverityLevel(str, Enum):
    """Final severity classification levels."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class AreaType(str, Enum):
    """Types of geographic areas."""

    RESIDENTIAL = "residential"
    COMMERCIAL = "commercial"
    INDUSTRIAL = "industrial"
    SCHOOL_ZONE = "school_zone"
    HOSPITAL_ZONE = "hospital_zone"
    MAIN_ROAD = "main_road"
    PARK = "park"
    OTHER = "other"


class AudioQuality(str, Enum):
    """Audio quality assessment levels."""

    EXCELLENT = "excellent"
    GOOD = "good"
    FAIR = "fair"
    POOR = "poor"
    UNINTELLIGIBLE = "unintelligible"


class BoundingBox(BaseModel):
    """Bounding box for object detection in images."""

    x: float = Field(..., description="X coordinate of top-left corner")
    y: float = Field(..., description="Y coordinate of top-left corner")
    width: float = Field(..., description="Width of the bounding box")
    height: float = Field(..., description="Height of the bounding box")
    confidence: float = Field(..., ge=0, le=1, description="Detection confidence")
    label: Optional[str] = Field(None, description="Object label")


class Classification(BaseModel):
    """Alternative classification result."""

    issue_type: IssueType
    confidence: float = Field(..., ge=0, le=1)


class ImageAnalysisResult(BaseModel):
    """Result of image analysis processing."""

    issue_type: IssueType = Field(..., description="Primary issue type identified")
    damage_level: DamageLevel = Field(..., description="Visual damage assessment")
    confidence: float = Field(..., ge=0, le=1, description="Overall confidence score")
    bounding_boxes: List[BoundingBox] = Field(
        default_factory=list, description="Detected objects and their locations"
    )
    alternative_classifications: List[Classification] = Field(
        default_factory=list, description="Alternative classifications with confidence"
    )
    quality_score: float = Field(
        ..., ge=0, le=1, description="Image quality assessment"
    )
    quality_issues: List[str] = Field(
        default_factory=list, description="Issues found during quality assessment"
    )
    requires_manual_review: bool = Field(
        default=False, description="Whether manual review is recommended"
    )
    analysis_metadata: Dict[str, any] = Field(
        default_factory=dict, description="Additional analysis metadata"
    )
    processing_time_ms: Optional[int] = Field(None, description="Processing time in milliseconds")


class VoiceAnalysisResult(BaseModel):
    """Result of voice processing and analysis."""

    transcription: str = Field(..., description="Speech-to-text transcription")
    language: str = Field(..., description="Detected language code")
    urgency_level: UrgencyLevel = Field(..., description="Extracted urgency level")
    urgency_keywords: List[str] = Field(
        default_factory=list, description="Keywords that indicated urgency"
    )
    confidence: float = Field(..., ge=0, le=1, description="Transcription confidence")
    audio_quality: AudioQuality = Field(..., description="Audio quality assessment")
    sentiment_score: float = Field(
        ..., ge=-1, le=1, description="Sentiment analysis score (-1 to 1)"
    )
    processing_time_ms: int = Field(..., description="Processing time in milliseconds")
    quality_issues: List[str] = Field(
        default_factory=list, description="Issues found during quality assessment"
    )
    requires_manual_review: bool = Field(
        default=False, description="Whether manual review is recommended"
    )
    analysis_metadata: Dict[str, any] = Field(
        default_factory=dict, description="Additional analysis metadata"
    )


class SensitiveArea(BaseModel):
    """Information about a sensitive area near the complaint location."""

    name: str = Field(..., description="Name of the sensitive area")
    type: AreaType = Field(..., description="Type of area")
    distance_meters: float = Field(..., description="Distance from complaint location")


class Infrastructure(BaseModel):
    """Information about critical infrastructure near the complaint location."""

    name: str = Field(..., description="Name of the infrastructure")
    type: str = Field(..., description="Type of infrastructure")
    distance_meters: float = Field(..., description="Distance from complaint location")
    criticality: str = Field(..., description="Criticality level")


class LocationAnalysisResult(BaseModel):
    """Result of location context analysis."""

    risk_level: RiskLevel = Field(..., description="Overall location risk assessment")
    sensitive_areas: List[SensitiveArea] = Field(
        default_factory=list, description="Nearby sensitive areas"
    )
    population_density: float = Field(
        ..., description="Population density (people per km²)"
    )
    critical_infrastructure: List[Infrastructure] = Field(
        default_factory=list, description="Nearby critical infrastructure"
    )
    area_type: AreaType = Field(..., description="Primary area type classification")
    traffic_level: str = Field(..., description="Traffic level assessment")
    processing_time_ms: int = Field(..., description="Processing time in milliseconds")


class Factor(BaseModel):
    """Contributing factor in severity assessment."""

    name: str = Field(..., description="Factor name")
    value: float = Field(..., description="Factor value")
    weight: float = Field(..., description="Factor weight in calculation")
    contribution: float = Field(..., description="Contribution to final score")


class SeverityAssessment(BaseModel):
    """Final severity assessment combining all analysis results."""

    final_severity: SeverityLevel = Field(..., description="Final severity classification")
    confidence: float = Field(..., ge=0, le=1, description="Assessment confidence")
    score: float = Field(..., ge=0, le=100, description="Numerical severity score")
    contributing_factors: List[Factor] = Field(
        ..., description="Factors that contributed to the assessment"
    )
    reasoning: str = Field(..., description="Human-readable explanation")
    algorithm_version: str = Field(..., description="Version of assessment algorithm")
    processing_time_ms: int = Field(..., description="Processing time in milliseconds")
    requires_manual_review: bool = Field(
        default=False, description="Whether manual review is recommended"
    )


class AnalysisStatus(BaseModel):
    """Status of analysis processing for a complaint."""

    complaint_id: str
    image_analysis_complete: bool = False
    voice_analysis_complete: bool = False
    location_analysis_complete: bool = False
    severity_assessment_complete: bool = False
    overall_complete: bool = False
    error_messages: List[str] = Field(default_factory=list)
    started_at: Optional[str] = None
    completed_at: Optional[str] = None