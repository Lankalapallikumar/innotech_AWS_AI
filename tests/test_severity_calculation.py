"""
Tests for severity calculation functionality.
"""

import pytest
from datetime import datetime

from shared.models.analysis import (
    DamageLevel, ImageAnalysisResult, LocationAnalysisResult, 
    SeverityLevel, UrgencyLevel, VoiceAnalysisResult
)
from shared.models.complaint import GPSCoordinates
from shared.models.geospatial import AreaType, RiskLevel
from shared.severity import SeverityCalculationRequest, SeverityCalculator


class TestSeverityCalculator:
    """Test the severity calculator functionality."""
    
    def test_severity_calculation_all_high(self):
        """Test severity calculation with all high-risk inputs."""
        calculator = SeverityCalculator()
        
        # Create high-risk analysis results
        image_analysis = ImageAnalysisResult(
            issue_type="roads",
            damage_level=DamageLevel.HIGH,
            confidence=0.9,
            quality_score=0.8,
            bounding_boxes=[],
            alternative_classifications=[]
        )
        
        voice_analysis = VoiceAnalysisResult(
            transcription="Emergency! Dangerous pothole blocking traffic",
            language="en",
            urgency_level=UrgencyLevel.HIGH,
            urgency_keywords=["emergency", "dangerous"],
            confidence=0.85,
            audio_quality="good"
        )
        
        location_analysis = LocationAnalysisResult(
            risk_level=RiskLevel.HIGH,
            area_type=AreaType.HOSPITAL_ZONE,
            population_density=2000,
            sensitive_areas=["Central Hospital"],
            critical_infrastructure=["Emergency Access Road"],
            risk_factors=["High traffic area", "Near hospital"],
            risk_score=8.5,
            confidence=0.9
        )
        
        coordinates = GPSCoordinates(latitude=40.7589, longitude=-73.9851)
        
        request = SeverityCalculationRequest(
            complaint_id="test-high-severity",
            coordinates=coordinates,
            image_analysis=image_analysis,
            voice_analysis=voice_analysis,
            location_analysis=location_analysis,
            similar_complaints_count=3
        )
        
        result = calculator.calculate_severity(request)
        
        assert result.final_severity in [SeverityLevel.HIGH, SeverityLevel.CRITICAL]
        assert result.confidence > 0.8
        assert len(result.contributing_factors) == 4
        assert "Emergency" in result.reasoning or "emergency" in result.reasoning
        assert result.algorithm_version == "1.0"
    
    def test_severity_calculation_all_low(self):
        """Test severity calculation with all low-risk inputs."""
        calculator = SeverityCalculator()
        
        # Create low-risk analysis results
        image_analysis = ImageAnalysisResult(
            issue_type="garbage",
            damage_level=DamageLevel.LOW,
            confidence=0.8,
            quality_score=0.7,
            bounding_boxes=[],
            alternative_classifications=[]
        )
        
        voice_analysis = VoiceAnalysisResult(
            transcription="Small litter issue in park",
            language="en",
            urgency_level=UrgencyLevel.LOW,
            urgency_keywords=[],
            confidence=0.7,
            audio_quality="good"
        )
        
        location_analysis = LocationAnalysisResult(
            risk_level=RiskLevel.LOW,
            area_type=AreaType.PARK,
            population_density=200,
            sensitive_areas=[],
            critical_infrastructure=[],
            risk_factors=[],
            risk_score=1.5,
            confidence=0.8
        )
        
        coordinates = GPSCoordinates(latitude=40.7282, longitude=-73.7949)
        
        request = SeverityCalculationRequest(
            complaint_id="test-low-severity",
            coordinates=coordinates,
            image_analysis=image_analysis,
            voice_analysis=voice_analysis,
            location_analysis=location_analysis,
            similar_complaints_count=0
        )
        
        result = calculator.calculate_severity(request)
        
        assert result.final_severity in [SeverityLevel.LOW, SeverityLevel.MEDIUM]
        assert result.confidence > 0.6
        assert len(result.contributing_factors) == 4
        assert result.algorithm_version == "1.0"
    
    def test_severity_calculation_missing_analysis(self):
        """Test severity calculation with missing analysis components."""
        calculator = SeverityCalculator()
        
        coordinates = GPSCoordinates(latitude=40.7500, longitude=-73.9800)
        
        request = SeverityCalculationRequest(
            complaint_id="test-missing-analysis",
            coordinates=coordinates,
            image_analysis=None,
            voice_analysis=None,
            location_analysis=None,
            similar_complaints_count=1
        )
        
        result = calculator.calculate_severity(request)
        
        assert result.final_severity == SeverityLevel.LOW
        assert result.confidence < 0.5
        assert len(result.contributing_factors) == 4
        assert "default" in result.reasoning.lower()
    
    def test_severity_level_determination(self):
        """Test severity level determination from scores."""
        calculator = SeverityCalculator()
        
        assert calculator.determine_severity_level(1.0) == SeverityLevel.LOW
        assert calculator.determine_severity_level(3.5) == SeverityLevel.MEDIUM
        assert calculator.determine_severity_level(5.5) == SeverityLevel.HIGH
        assert calculator.determine_severity_level(8.0) == SeverityLevel.CRITICAL
    
    def test_component_score_calculations(self):
        """Test individual component score calculations."""
        calculator = SeverityCalculator()
        
        # Test image score calculation
        high_damage_image = ImageAnalysisResult(
            issue_type="roads",
            damage_level=DamageLevel.HIGH,
            confidence=0.9,
            quality_score=0.8,
            bounding_boxes=[],
            alternative_classifications=[]
        )
        
        score, factors = calculator.calculate_image_score(high_damage_image)
        assert score > 6.0  # High damage with high confidence
        assert len(factors) >= 2
        
        # Test voice score calculation
        high_urgency_voice = VoiceAnalysisResult(
            transcription="Emergency situation",
            language="en",
            urgency_level=UrgencyLevel.HIGH,
            urgency_keywords=["emergency"],
            confidence=0.8,
            audio_quality="good"
        )
        
        score, factors = calculator.calculate_voice_score(high_urgency_voice)
        assert score > 5.0  # High urgency with good confidence
        assert len(factors) >= 2
        
        # Test frequency score calculation
        score, factors = calculator.calculate_frequency_score(5)
        assert score > 1.0  # Multiple complaints should increase score
        assert len(factors) >= 2
    
    def test_confidence_calculation(self):
        """Test overall confidence calculation."""
        calculator = SeverityCalculator()
        
        high_conf_image = ImageAnalysisResult(
            issue_type="roads",
            damage_level=DamageLevel.MEDIUM,
            confidence=0.9,
            quality_score=0.8,
            bounding_boxes=[],
            alternative_classifications=[]
        )
        
        high_conf_voice = VoiceAnalysisResult(
            transcription="Road issue",
            language="en",
            urgency_level=UrgencyLevel.MEDIUM,
            urgency_keywords=[],
            confidence=0.85,
            audio_quality="good"
        )
        
        confidence = calculator.calculate_confidence(
            high_conf_image, high_conf_voice, None
        )
        
        assert 0.8 <= confidence <= 1.0
        
        # Test with no analysis
        confidence = calculator.calculate_confidence(None, None, None)
        assert confidence == 0.3


def test_severity_calculation_request():
    """Test severity calculation request model."""
    coordinates = GPSCoordinates(latitude=40.7589, longitude=-73.9851)
    
    request = SeverityCalculationRequest(
        complaint_id="test-request",
        coordinates=coordinates,
        similar_complaints_count=2
    )
    
    assert request.complaint_id == "test-request"
    assert request.coordinates == coordinates
    assert request.similar_complaints_count == 2
    assert request.image_analysis is None
    assert request.voice_analysis is None
    assert request.location_analysis is None