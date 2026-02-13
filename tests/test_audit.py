"""
Tests for audit and transparency functionality.
"""

import pytest
from datetime import datetime

from shared.audit import AuditLogger
from shared.models.audit import ActorType, AuditAction
from shared.models.complaint import ComplaintStatus


class TestAuditLogger:
    """Test the audit logger functionality."""
    
    def test_audit_logger_initialization(self):
        """Test audit logger initialization."""
        logger = AuditLogger()
        assert logger is not None
    
    def test_action_summary_generation(self):
        """Test action summary generation."""
        logger = AuditLogger()
        
        # Mock audit entry
        class MockEntry:
            def __init__(self, action, details):
                self.action = action
                self.details = details
                self.actor_id = "test-actor"
        
        # Test different action types
        entry = MockEntry(AuditAction.COMPLAINT_SUBMITTED, {})
        summary = logger._generate_action_summary(entry)
        assert "Citizen submitted complaint" in summary
        
        entry = MockEntry(AuditAction.SEVERITY_CALCULATED, {"final_severity": "HIGH"})
        summary = logger._generate_action_summary(entry)
        assert "HIGH" in summary
        
        entry = MockEntry(AuditAction.ESCALATION_TRIGGERED, {"assigned_department": "Public Works"})
        summary = logger._generate_action_summary(entry)
        assert "Public Works" in summary
    
    def test_complaint_summary_generation(self):
        """Test complaint summary generation."""
        logger = AuditLogger()
        
        # Mock audit entries
        class MockEntry:
            def __init__(self, action, timestamp, details=None, actor=ActorType.SYSTEM):
                self.action = action
                self.created_at = timestamp
                self.details = details or {}
                self.actor_type = actor
        
        base_time = datetime.utcnow()
        entries = [
            MockEntry(AuditAction.COMPLAINT_SUBMITTED, base_time, actor=ActorType.CITIZEN),
            MockEntry(AuditAction.SEVERITY_CALCULATED, base_time, {"final_severity": "HIGH", "confidence": 0.85}),
            MockEntry(AuditAction.ESCALATION_TRIGGERED, base_time, {"assigned_department": "Public Works", "workflow_type": "priority_assignment"})
        ]
        
        actions_summary = {
            "complaint_submitted": 1,
            "severity_calculated": 1,
            "complaint_escalated": 1
        }
        
        summary = logger._generate_complaint_summary(entries, actions_summary)
        
        assert "Complaint submitted" in summary
        assert "HIGH" in summary
        assert "Public Works" in summary
        assert "priority_assignment" in summary


def test_audit_action_enum():
    """Test audit action enumeration."""
    assert AuditAction.COMPLAINT_SUBMITTED == "complaint_submitted"
    assert AuditAction.IMAGE_ANALYZED == "image_analyzed"
    assert AuditAction.VOICE_PROCESSED == "voice_processed"
    assert AuditAction.LOCATION_ANALYZED == "location_analyzed"
    assert AuditAction.SEVERITY_CALCULATED == "severity_calculated"
    assert AuditAction.ESCALATION_TRIGGERED == "escalation_triggered"
    assert AuditAction.COMPLAINT_ASSIGNED == "complaint_assigned"
    assert AuditAction.COMPLAINT_UPDATED == "complaint_updated"
    assert AuditAction.COMPLAINT_RESOLVED == "complaint_resolved"
    assert AuditAction.MANUAL_REVIEW_REQUESTED == "manual_review_requested"


def test_actor_type_enum():
    """Test actor type enumeration."""
    assert ActorType.SYSTEM == "system"
    assert ActorType.CITIZEN == "citizen"
    assert ActorType.OFFICER == "officer"
    assert ActorType.ADMIN == "admin"