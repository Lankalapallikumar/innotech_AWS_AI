"""
Severity calculation utilities and algorithms.
"""

import logging
from datetime import datetime
from typing import Dict, List, Optional, Tuple

from .models.analysis import (
    DamageLevel, Factor, ImageAnalysisResult, LocationAnalysisResult, 
    SeverityAssessment, SeverityLevel, UrgencyLevel, VoiceAnalysisResult
)
from .models.complaint import GPSCoordinates
from .models.geospatial import RiskLevel

logger = logging.getLogger(__name__)


class SeverityCalculationRequest:
    """Request model for severity calculation."""
    
    def __init__(
        self,
        complaint_id: str,
        coordinates: GPSCoordinates,
        image_analysis: Optional[ImageAnalysisResult] = None,
        voice_analysis: Optional[VoiceAnalysisResult] = None,
        location_analysis: Optional[LocationAnalysisResult] = None,
        similar_complaints_count: int = 0
    ):
        self.complaint_id = complaint_id
        self.coordinates = coordinates
        self.image_analysis = image_analysis
        self.voice_analysis = voice_analysis
        self.location_analysis = location_analysis
        self.similar_complaints_count = similar_complaints_count


class SeverityCalculator:
    """Handles severity calculation using weighted algorithms."""
    
    def __init__(self):
        # Configurable weights for different factors
        self.weights = {
            "image_damage": 0.35,
            "voice_urgency": 0.25,
            "location_risk": 0.30,
            "complaint_frequency": 0.10
        }
        
        # Score mappings for different levels
        self.damage_scores = {
            DamageLevel.LOW: 2.0,
            DamageLevel.MEDIUM: 5.0,
            DamageLevel.HIGH: 8.0
        }
        
        self.urgency_scores = {
            UrgencyLevel.LOW: 1.0,
            UrgencyLevel.MEDIUM: 4.0,
            UrgencyLevel.HIGH: 7.0
        }
        
        self.risk_scores = {
            RiskLevel.LOW: 1.5,
            RiskLevel.MEDIUM: 4.5,
            RiskLevel.HIGH: 7.5
        }
    
    def calculate_image_score(self, image_analysis: Optional[ImageAnalysisResult]) -> Tuple[float, List[str]]:
        """Calculate score contribution from image analysis."""
        if not image_analysis:
            return 2.0, ["No image analysis available - using default score"]
        
        factors = []
        base_score = self.damage_scores.get(image_analysis.damage_level, 2.0)
        
        # Adjust based on confidence
        confidence_multiplier = max(0.5, image_analysis.confidence)
        adjusted_score = base_score * confidence_multiplier
        
        factors.append(f"Image damage level: {image_analysis.damage_level.value}")
        factors.append(f"Analysis confidence: {image_analysis.confidence:.2f}")
        
        if image_analysis.confidence < 0.7:
            factors.append("Low confidence in image analysis")
        
        return adjusted_score, factors
    
    def calculate_voice_score(self, voice_analysis: Optional[VoiceAnalysisResult]) -> Tuple[float, List[str]]:
        """Calculate score contribution from voice analysis."""
        if not voice_analysis:
            return 1.0, ["No voice analysis available - using default score"]
        
        factors = []
        base_score = self.urgency_scores.get(voice_analysis.urgency_level, 1.0)
        
        # Adjust based on confidence and audio quality
        confidence_multiplier = max(0.5, voice_analysis.confidence)
        adjusted_score = base_score * confidence_multiplier
        
        factors.append(f"Voice urgency level: {voice_analysis.urgency_level.value}")
        factors.append(f"Analysis confidence: {voice_analysis.confidence:.2f}")
        
        if voice_analysis.urgency_keywords:
            factors.append(f"Urgency keywords detected: {', '.join(voice_analysis.urgency_keywords)}")
        
        if voice_analysis.confidence < 0.7:
            factors.append("Low confidence in voice analysis")
        
        return adjusted_score, factors
    
    def calculate_location_score(self, location_analysis: Optional[LocationAnalysisResult]) -> Tuple[float, List[str]]:
        """Calculate score contribution from location analysis."""
        if not location_analysis:
            return 1.5, ["No location analysis available - using default score"]
        
        factors = []
        
        # Use the risk score directly from location analysis
        base_score = location_analysis.risk_score
        
        # Adjust based on confidence
        confidence_multiplier = max(0.5, location_analysis.confidence)
        adjusted_score = base_score * confidence_multiplier
        
        factors.append(f"Location risk level: {location_analysis.risk_level.value}")
        factors.append(f"Risk score: {location_analysis.risk_score:.2f}")
        factors.append(f"Area type: {location_analysis.area_type.value}")
        
        if location_analysis.sensitive_areas:
            factors.append(f"Near sensitive areas: {', '.join(location_analysis.sensitive_areas[:3])}")
        
        if location_analysis.critical_infrastructure:
            factors.append(f"Near critical infrastructure: {', '.join(location_analysis.critical_infrastructure[:3])}")
        
        return adjusted_score, factors
    
    def calculate_frequency_score(self, similar_complaints_count: int) -> Tuple[float, List[str]]:
        """Calculate score contribution from complaint frequency."""
        factors = []
        
        if similar_complaints_count == 0:
            return 1.0, ["No similar complaints in area"]
        
        # Logarithmic scaling for frequency impact
        import math
        frequency_multiplier = 1.0 + math.log(similar_complaints_count + 1) * 0.5
        base_score = min(3.0, frequency_multiplier)  # Cap at 3.0
        
        factors.append(f"Similar complaints in area: {similar_complaints_count}")
        factors.append(f"Frequency multiplier: {frequency_multiplier:.2f}")
        
        return base_score, factors
    
    def determine_severity_level(self, weighted_score: float) -> SeverityLevel:
        """Determine severity level from weighted score."""
        if weighted_score >= 7.0:
            return SeverityLevel.CRITICAL
        elif weighted_score >= 5.0:
            return SeverityLevel.HIGH
        elif weighted_score >= 3.0:
            return SeverityLevel.MEDIUM
        else:
            return SeverityLevel.LOW
    
    def calculate_confidence(
        self, 
        image_analysis: Optional[ImageAnalysisResult],
        voice_analysis: Optional[VoiceAnalysisResult],
        location_analysis: Optional[LocationAnalysisResult]
    ) -> float:
        """Calculate overall confidence in the severity assessment."""
        confidences = []
        weights = []
        
        if image_analysis:
            confidences.append(image_analysis.confidence)
            weights.append(self.weights["image_damage"])
        
        if voice_analysis:
            confidences.append(voice_analysis.confidence)
            weights.append(self.weights["voice_urgency"])
        
        if location_analysis:
            confidences.append(location_analysis.confidence)
            weights.append(self.weights["location_risk"])
        
        if not confidences:
            return 0.3  # Low confidence if no analysis available
        
        # Weighted average of confidences
        total_weight = sum(weights)
        if total_weight == 0:
            return 0.5
        
        weighted_confidence = sum(c * w for c, w in zip(confidences, weights)) / total_weight
        return min(1.0, weighted_confidence)
    
    def generate_reasoning(
        self,
        weighted_score: float,
        severity_level: SeverityLevel,
        all_factors: List[str],
        component_scores: Dict[str, float]
    ) -> str:
        """Generate human-readable reasoning for the severity decision."""
        reasoning_parts = [
            f"Severity Level: {severity_level.value.upper()}",
            f"Overall Score: {weighted_score:.2f}/10.0",
            "",
            "Component Scores:"
        ]
        
        for component, score in component_scores.items():
            weight = self.weights.get(component, 0)
            weighted_contribution = score * weight
            reasoning_parts.append(
                f"  {component.replace('_', ' ').title()}: {score:.2f} "
                f"(weight: {weight:.2f}, contribution: {weighted_contribution:.2f})"
            )
        
        reasoning_parts.extend(["", "Contributing Factors:"])
        for factor in all_factors:
            reasoning_parts.append(f"  • {factor}")
        
        return "\n".join(reasoning_parts)
    
    def calculate_severity(self, request: SeverityCalculationRequest) -> SeverityAssessment:
        """Calculate comprehensive severity assessment."""
        try:
            logger.info(f"Calculating severity for complaint {request.complaint_id}")
            
            # Calculate component scores
            image_score, image_factors = self.calculate_image_score(request.image_analysis)
            voice_score, voice_factors = self.calculate_voice_score(request.voice_analysis)
            location_score, location_factors = self.calculate_location_score(request.location_analysis)
            frequency_score, frequency_factors = self.calculate_frequency_score(request.similar_complaints_count)
            
            # Store component scores for transparency
            component_scores = {
                "image_damage": image_score,
                "voice_urgency": voice_score,
                "location_risk": location_score,
                "complaint_frequency": frequency_score
            }
            
            # Calculate weighted score
            weighted_score = (
                image_score * self.weights["image_damage"] +
                voice_score * self.weights["voice_urgency"] +
                location_score * self.weights["location_risk"] +
                frequency_score * self.weights["complaint_frequency"]
            )
            
            # Determine severity level
            severity_level = self.determine_severity_level(weighted_score)
            
            # Calculate confidence
            confidence = self.calculate_confidence(
                request.image_analysis,
                request.voice_analysis,
                request.location_analysis
            )
            
            # Collect all factors
            all_factors = image_factors + voice_factors + location_factors + frequency_factors
            
            # Generate reasoning
            reasoning = self.generate_reasoning(
                weighted_score, severity_level, all_factors, component_scores
            )
            
            # Create contributing factors list
            contributing_factors = []
            for component, score in component_scores.items():
                weight = self.weights[component]
                contribution = score * weight
                contributing_factors.append(Factor(
                    name=component.replace("_", " ").title(),
                    value=score,
                    weight=weight,
                    contribution=contribution
                ))
            
            logger.info(f"Severity calculation completed for complaint {request.complaint_id}: "
                       f"level={severity_level.value}, score={weighted_score:.2f}")
            
            return SeverityAssessment(
                final_severity=severity_level,
                confidence=confidence,
                score=weighted_score * 10,  # Scale to 0-100
                contributing_factors=contributing_factors,
                reasoning=reasoning,
                algorithm_version="1.0",
                processing_time_ms=0  # TODO: Add actual timing
            )
            
        except Exception as e:
            logger.error(f"Error calculating severity for complaint {request.complaint_id}: {e}")
            # Return default low severity assessment
            return SeverityAssessment(
                final_severity=SeverityLevel.LOW,
                confidence=0.1,
                score=10.0,  # Low score on 0-100 scale
                contributing_factors=[Factor(
                    name="Error in calculation",
                    value=1.0,
                    weight=1.0,
                    contribution=1.0
                )],
                reasoning=f"Severity calculation failed: {str(e)}. Using default LOW severity.",
                algorithm_version="1.0",
                processing_time_ms=0
            )


# Global calculator instance
severity_calculator = SeverityCalculator()