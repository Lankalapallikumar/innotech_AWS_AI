"""
Audit trail and transparency utilities.
"""

import logging
from datetime import datetime
from typing import Dict, List, Optional

from .database import get_sync_db
from .models.audit import ActorType, AuditAction, AuditEntry, TransparencyReport
from .models.complaint import ComplaintStatus

logger = logging.getLogger(__name__)


class AuditLogger:
    """Handles audit trail logging and transparency reporting."""
    
    def __init__(self):
        pass
    
    def log_entry(
        self,
        complaint_id: str,
        action: AuditAction,
        actor: ActorType,
        actor_id: str,
        details: Dict,
        reasoning: Optional[str] = None
    ) -> bool:
        """Log an audit entry for a complaint action."""
        try:
            with get_sync_db() as db:
                audit_entry = AuditEntry(
                    complaint_id=complaint_id,
                    action=action,
                    actor_type=actor,
                    actor_id=actor_id,
                    description=reasoning or f"Action: {action.value}",
                    details=details,
                    reasoning=reasoning,
                    created_at=datetime.utcnow()
                )
                
                db.add(audit_entry)
                db.commit()
                
                logger.info(f"Audit entry logged for complaint {complaint_id}: "
                           f"action={action.value}, actor={actor.value}")
                return True
                
        except Exception as e:
            logger.error(f"Error logging audit entry for complaint {complaint_id}: {e}")
            return False
    
    def log_complaint_submission(
        self,
        complaint_id: str,
        citizen_id: str,
        submission_details: Dict
    ) -> bool:
        """Log complaint submission audit entry."""
        return self.log_entry(
            complaint_id=complaint_id,
            action=AuditAction.COMPLAINT_SUBMITTED,
            actor=ActorType.CITIZEN,
            actor_id=citizen_id,
            details=submission_details,
            reasoning="Citizen submitted new complaint"
        )
    
    def log_image_analysis(
        self,
        complaint_id: str,
        analysis_results: Dict
    ) -> bool:
        """Log image analysis audit entry."""
        return self.log_entry(
            complaint_id=complaint_id,
            action=AuditAction.IMAGE_ANALYZED,
            actor=ActorType.SYSTEM,
            actor_id="image-analysis-service",
            details=analysis_results,
            reasoning=f"AI image analysis completed with {analysis_results.get('confidence', 0):.2f} confidence"
        )
    
    def log_voice_analysis(
        self,
        complaint_id: str,
        analysis_results: Dict
    ) -> bool:
        """Log voice analysis audit entry."""
        return self.log_entry(
            complaint_id=complaint_id,
            action=AuditAction.VOICE_PROCESSED,
            actor=ActorType.SYSTEM,
            actor_id="voice-processing-service",
            details=analysis_results,
            reasoning=f"AI voice analysis completed with {analysis_results.get('confidence', 0):.2f} confidence"
        )
    
    def log_location_analysis(
        self,
        complaint_id: str,
        analysis_results: Dict
    ) -> bool:
        """Log location analysis audit entry."""
        return self.log_entry(
            complaint_id=complaint_id,
            action=AuditAction.LOCATION_ANALYZED,
            actor=ActorType.SYSTEM,
            actor_id="location-analysis-service",
            details=analysis_results,
            reasoning=f"Location risk analysis completed: {analysis_results.get('risk_level', 'unknown')} risk"
        )
    
    def log_severity_calculation(
        self,
        complaint_id: str,
        severity_results: Dict
    ) -> bool:
        """Log severity calculation audit entry."""
        return self.log_entry(
            complaint_id=complaint_id,
            action=AuditAction.SEVERITY_CALCULATED,
            actor=ActorType.SYSTEM,
            actor_id="severity-calculator-service",
            details=severity_results,
            reasoning=f"Severity calculated as {severity_results.get('final_severity', 'unknown')} "
                     f"with {severity_results.get('confidence', 0):.2f} confidence"
        )
    
    def log_escalation(
        self,
        complaint_id: str,
        escalation_results: Dict
    ) -> bool:
        """Log escalation audit entry."""
        return self.log_entry(
            complaint_id=complaint_id,
            action=AuditAction.ESCALATION_TRIGGERED,
            actor=ActorType.SYSTEM,
            actor_id="escalation-engine-service",
            details=escalation_results,
            reasoning=f"Complaint escalated to {escalation_results.get('assigned_department', 'unknown')} "
                     f"with {escalation_results.get('workflow_type', 'standard')} workflow"
        )
    
    def log_assignment(
        self,
        complaint_id: str,
        officer_id: str,
        assignment_details: Dict
    ) -> bool:
        """Log officer assignment audit entry."""
        return self.log_entry(
            complaint_id=complaint_id,
            action=AuditAction.COMPLAINT_ASSIGNED,
            actor=ActorType.SYSTEM,
            actor_id="escalation-engine-service",
            details=assignment_details,
            reasoning=f"Complaint assigned to officer {officer_id}"
        )
    
    def log_status_update(
        self,
        complaint_id: str,
        actor_id: str,
        old_status: ComplaintStatus,
        new_status: ComplaintStatus,
        update_details: Dict
    ) -> bool:
        """Log status update audit entry."""
        return self.log_entry(
            complaint_id=complaint_id,
            action=AuditAction.COMPLAINT_UPDATED,
            actor=ActorType.OFFICER,
            actor_id=actor_id,
            details={
                "old_status": old_status.value,
                "new_status": new_status.value,
                **update_details
            },
            reasoning=f"Status updated from {old_status.value} to {new_status.value}"
        )
    
    def log_resolution(
        self,
        complaint_id: str,
        officer_id: str,
        resolution_details: Dict
    ) -> bool:
        """Log complaint resolution audit entry."""
        return self.log_entry(
            complaint_id=complaint_id,
            action=AuditAction.COMPLAINT_RESOLVED,
            actor=ActorType.OFFICER,
            actor_id=officer_id,
            details=resolution_details,
            reasoning="Complaint marked as resolved with evidence provided"
        )
    
    def log_manual_review(
        self,
        complaint_id: str,
        reviewer_id: str,
        review_details: Dict
    ) -> bool:
        """Log manual review audit entry."""
        return self.log_entry(
            complaint_id=complaint_id,
            action=AuditAction.MANUAL_REVIEW_REQUESTED,
            actor=ActorType.OFFICER,
            actor_id=reviewer_id,
            details=review_details,
            reasoning="Manual review conducted due to low AI confidence or complexity"
        )
    
    def get_audit_trail(self, complaint_id: str) -> List[AuditEntry]:
        """Get complete audit trail for a complaint."""
        try:
            with get_sync_db() as db:
                entries = db.query(AuditEntry).filter(
                    AuditEntry.complaint_id == complaint_id
                ).order_by(AuditEntry.created_at.asc()).all()
                
                return entries
                
        except Exception as e:
            logger.error(f"Error retrieving audit trail for complaint {complaint_id}: {e}")
            return []
    
    def generate_transparency_report(self, complaint_id: str) -> Optional[TransparencyReport]:
        """Generate comprehensive transparency report for a complaint."""
        try:
            audit_entries = self.get_audit_trail(complaint_id)
            
            if not audit_entries:
                return None
            
            # Organize entries by action type
            actions_summary = {}
            decision_points = []
            timeline = []
            
            for entry in audit_entries:
                # Count actions
                action_key = entry.action.value
                if action_key not in actions_summary:
                    actions_summary[action_key] = 0
                actions_summary[action_key] += 1
                
                # Identify decision points
                if entry.action in [
                    AuditAction.SEVERITY_CALCULATED,
                    AuditAction.ESCALATION_TRIGGERED,
                    AuditAction.COMPLAINT_ASSIGNED,
                    AuditAction.COMPLAINT_RESOLVED
                ]:
                    decision_points.append({
                        "timestamp": entry.created_at.isoformat(),
                        "action": entry.action.value,
                        "actor": entry.actor_type.value,
                        "reasoning": entry.reasoning or "No reasoning provided",
                        "details": entry.details
                    })
                
                # Build timeline
                timeline.append({
                    "timestamp": entry.created_at.isoformat(),
                    "action": entry.action.value,
                    "actor": entry.actor_type.value,
                    "actor_id": entry.actor_id,
                    "summary": self._generate_action_summary(entry)
                })
            
            # Calculate processing metrics
            first_entry = audit_entries[0]
            last_entry = audit_entries[-1]
            total_processing_time = (last_entry.created_at - first_entry.created_at).total_seconds()
            
            # Generate summary
            summary = self._generate_complaint_summary(audit_entries, actions_summary)
            
            return TransparencyReport(
                complaint_id=complaint_id,
                citizen_id="unknown",  # Would need to be passed in or looked up
                status="unknown",      # Would need to be looked up
                submitted_at=first_entry.created_at,
                audit_trail=[AuditEntryResponse.from_orm(entry) for entry in audit_entries]
            )
            
        except Exception as e:
            logger.error(f"Error generating transparency report for complaint {complaint_id}: {e}")
            return None
    
    def _generate_action_summary(self, entry: AuditEntry) -> str:
        """Generate human-readable summary for an audit entry."""
        action_templates = {
            AuditAction.COMPLAINT_SUBMITTED: "Citizen submitted complaint",
            AuditAction.IMAGE_ANALYZED: f"AI analyzed image with {entry.details.get('confidence', 0):.0%} confidence",
            AuditAction.VOICE_PROCESSED: f"AI processed voice note with {entry.details.get('confidence', 0):.0%} confidence",
            AuditAction.LOCATION_ANALYZED: f"Location assessed as {entry.details.get('risk_level', 'unknown')} risk",
            AuditAction.SEVERITY_CALCULATED: f"Severity determined as {entry.details.get('final_severity', 'unknown')}",
            AuditAction.ESCALATION_TRIGGERED: f"Escalated to {entry.details.get('assigned_department', 'department')}",
            AuditAction.COMPLAINT_ASSIGNED: f"Assigned to officer {entry.actor_id}",
            AuditAction.COMPLAINT_UPDATED: f"Status changed to {entry.details.get('new_status', 'unknown')}",
            AuditAction.COMPLAINT_RESOLVED: "Complaint resolved with evidence",
            AuditAction.MANUAL_REVIEW_REQUESTED: f"Manual review by {entry.actor_id}"
        }
        
        return action_templates.get(entry.action, f"Action: {entry.action.value}")
    
    def _generate_complaint_summary(
        self, 
        audit_entries: List[AuditEntry], 
        actions_summary: Dict
    ) -> str:
        """Generate overall summary of complaint processing."""
        first_entry = audit_entries[0]
        last_entry = audit_entries[-1]
        
        # Find key decision entries
        severity_entry = next((e for e in audit_entries if e.action == AuditAction.SEVERITY_CALCULATED), None)
        escalation_entry = next((e for e in audit_entries if e.action == AuditAction.ESCALATION_TRIGGERED), None)
        resolution_entry = next((e for e in audit_entries if e.action == AuditAction.COMPLAINT_RESOLVED), None)
        
        summary_parts = [
            f"Complaint submitted on {first_entry.created_at.strftime('%Y-%m-%d %H:%M:%S')} UTC"
        ]
        
        if severity_entry:
            severity = severity_entry.details.get('final_severity', 'unknown')
            confidence = severity_entry.details.get('confidence', 0)
            summary_parts.append(f"AI determined severity as {severity} with {confidence:.0%} confidence")
        
        if escalation_entry:
            department = escalation_entry.details.get('assigned_department', 'unknown')
            workflow = escalation_entry.details.get('workflow_type', 'standard')
            summary_parts.append(f"Escalated to {department} using {workflow} workflow")
        
        if resolution_entry:
            summary_parts.append(f"Resolved on {resolution_entry.created_at.strftime('%Y-%m-%d %H:%M:%S')} UTC")
        else:
            summary_parts.append(f"Last updated on {last_entry.created_at.strftime('%Y-%m-%d %H:%M:%S')} UTC")
        
        # Add processing statistics
        ai_actions = sum(1 for e in audit_entries if e.actor_type == ActorType.SYSTEM)
        human_actions = sum(1 for e in audit_entries if e.actor_type in [ActorType.OFFICER, ActorType.CITIZEN])
        
        summary_parts.append(f"Processing involved {ai_actions} AI decisions and {human_actions} human actions")
        
        return " | ".join(summary_parts)


# Global audit logger instance
audit_logger = AuditLogger()