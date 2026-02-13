"""
Tests for escalation engine functionality.
"""

import pytest
from datetime import datetime, timedelta

from shared.escalation import EscalationEngine, EscalationRequest
from shared.models.analysis import SeverityLevel


class TestEscalationEngine:
    """Test the escalation engine functionality."""
    
    def test_workflow_type_determination(self):
        """Test workflow type determination based on severity."""
        engine = EscalationEngine()
        
        assert engine.determine_workflow_type(SeverityLevel.CRITICAL) == "emergency_response"
        assert engine.determine_workflow_type(SeverityLevel.HIGH) == "priority_assignment"
        assert engine.determine_workflow_type(SeverityLevel.MEDIUM) == "standard_workflow"
        assert engine.determine_workflow_type(SeverityLevel.LOW) == "maintenance_backlog"
    
    def test_sla_hours_mapping(self):
        """Test SLA hours mapping for different severity levels."""
        engine = EscalationEngine()
        
        assert engine.sla_hours[SeverityLevel.CRITICAL] == 2
        assert engine.sla_hours[SeverityLevel.HIGH] == 24
        assert engine.sla_hours[SeverityLevel.MEDIUM] == 72
        assert engine.sla_hours[SeverityLevel.LOW] == 168
    
    def test_priority_levels_mapping(self):
        """Test priority levels mapping for different severity levels."""
        engine = EscalationEngine()
        
        assert engine.priority_levels[SeverityLevel.CRITICAL] == 1
        assert engine.priority_levels[SeverityLevel.HIGH] == 2
        assert engine.priority_levels[SeverityLevel.MEDIUM] == 3
        assert engine.priority_levels[SeverityLevel.LOW] == 4
    
    def test_department_mapping(self):
        """Test issue type to department mapping."""
        engine = EscalationEngine()
        
        assert "roads" in engine.department_mapping
        assert "garbage" in engine.department_mapping
        assert "water_leakage" in engine.department_mapping
        assert "streetlights" in engine.department_mapping
        assert "drainage" in engine.department_mapping
    
    def test_next_review_date_calculation(self):
        """Test next review date calculation."""
        engine = EscalationEngine()
        
        # Test critical severity (2 hour SLA, should review in 1 hour due to max(1, 2//4))
        before_time = datetime.utcnow()
        review_date = engine.calculate_next_review_date(SeverityLevel.CRITICAL)
        after_time = datetime.utcnow()
        
        # Should be between 55-65 minutes from now (allowing for test execution time)
        expected_min = before_time + timedelta(minutes=55)
        expected_max = after_time + timedelta(minutes=65)
        assert expected_min <= review_date <= expected_max
        
        # Test low severity (168 hour SLA, should review in 42 hours (168//4))
        before_time = datetime.utcnow()
        review_date = engine.calculate_next_review_date(SeverityLevel.LOW)
        after_time = datetime.utcnow()
        
        expected_min = before_time + timedelta(hours=41)
        expected_max = after_time + timedelta(hours=43)
        assert expected_min <= review_date <= expected_max
    
    def test_escalation_reason_generation(self):
        """Test escalation reason generation."""
        engine = EscalationEngine()
        
        reason = engine.generate_escalation_reason(
            SeverityLevel.CRITICAL,
            "roads",
            "Public Works Department",
            "John Doe"
        )
        
        assert "CRITICAL" in reason
        assert "Roads" in reason
        assert "Public Works Department" in reason
        assert "John Doe" in reason
        assert "EMERGENCY RESPONSE ACTIVATED" in reason
    
    def test_escalation_request_creation(self):
        """Test escalation request model."""
        request = EscalationRequest(
            complaint_id="test-complaint-123",
            severity_level=SeverityLevel.HIGH,
            issue_type="roads",
            municipality_id="muni-001",
            location_coordinates=(40.7589, -73.9851),
            citizen_id="citizen-456"
        )
        
        assert request.complaint_id == "test-complaint-123"
        assert request.severity_level == SeverityLevel.HIGH
        assert request.issue_type == "roads"
        assert request.municipality_id == "muni-001"
        assert request.location_coordinates == (40.7589, -73.9851)
        assert request.citizen_id == "citizen-456"


def test_escalation_engine_initialization():
    """Test escalation engine initialization."""
    engine = EscalationEngine()
    
    assert len(engine.sla_hours) == 4
    assert len(engine.priority_levels) == 4
    assert len(engine.department_mapping) >= 5
    
    # Verify all severity levels are covered
    for severity in SeverityLevel:
        assert severity in engine.sla_hours
        assert severity in engine.priority_levels