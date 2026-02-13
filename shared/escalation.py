"""
Escalation engine utilities and workflow management.
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from .models.analysis import SeverityLevel
from .models.complaint import ComplaintStatus
from .models.municipality import Department, DepartmentType, Officer, OfficerRole
from .database import get_sync_db

logger = logging.getLogger(__name__)


class EscalationRequest:
    """Request model for escalation processing."""
    
    def __init__(
        self,
        complaint_id: str,
        severity_level: SeverityLevel,
        issue_type: str,
        municipality_id: str,
        location_coordinates: tuple,
        citizen_id: str
    ):
        self.complaint_id = complaint_id
        self.severity_level = severity_level
        self.issue_type = issue_type
        self.municipality_id = municipality_id
        self.location_coordinates = location_coordinates
        self.citizen_id = citizen_id


class EscalationResult:
    """Result model for escalation processing."""
    
    def __init__(
        self,
        complaint_id: str,
        assigned_department: str,
        assigned_officer: Optional[str],
        workflow_type: str,
        sla_hours: int,
        priority_level: int,
        escalation_reason: str,
        next_review_date: datetime,
        notification_recipients: List[str]
    ):
        self.complaint_id = complaint_id
        self.assigned_department = assigned_department
        self.assigned_officer = assigned_officer
        self.workflow_type = workflow_type
        self.sla_hours = sla_hours
        self.priority_level = priority_level
        self.escalation_reason = escalation_reason
        self.next_review_date = next_review_date
        self.notification_recipients = notification_recipients


class EscalationEngine:
    """Handles complaint escalation and workflow assignment."""
    
    def __init__(self):
        # SLA definitions by severity level (in hours)
        self.sla_hours = {
            SeverityLevel.CRITICAL: 2,   # 2 hours
            SeverityLevel.HIGH: 24,      # 24 hours
            SeverityLevel.MEDIUM: 72,    # 3 days
            SeverityLevel.LOW: 168       # 7 days
        }
        
        # Priority levels (1 = highest, 5 = lowest)
        self.priority_levels = {
            SeverityLevel.CRITICAL: 1,
            SeverityLevel.HIGH: 2,
            SeverityLevel.MEDIUM: 3,
            SeverityLevel.LOW: 4
        }
        
        # Issue type to department mapping
        self.department_mapping = {
            "roads": DepartmentType.PUBLIC_WORKS,
            "garbage": DepartmentType.SANITATION,
            "water_leakage": DepartmentType.WATER_UTILITIES,
            "streetlights": DepartmentType.ELECTRICAL,
            "drainage": DepartmentType.PUBLIC_WORKS
        }
    
    def determine_workflow_type(self, severity_level: SeverityLevel) -> str:
        """Determine workflow type based on severity."""
        workflow_types = {
            SeverityLevel.CRITICAL: "emergency_response",
            SeverityLevel.HIGH: "priority_assignment",
            SeverityLevel.MEDIUM: "standard_workflow",
            SeverityLevel.LOW: "maintenance_backlog"
        }
        return workflow_types.get(severity_level, "standard_workflow")
    
    def find_appropriate_department(self, issue_type: str, municipality_id: str) -> Optional[Department]:
        """Find the appropriate department for the issue type."""
        try:
            with get_sync_db() as db:
                department_type = self.department_mapping.get(issue_type, DepartmentType.PUBLIC_WORKS)
                
                department = db.query(Department).filter(
                    Department.municipality_id == municipality_id,
                    Department.department_type == department_type,
                    Department.is_active == True
                ).first()
                
                # Fallback to any active department if specific type not found
                if not department:
                    department = db.query(Department).filter(
                        Department.municipality_id == municipality_id,
                        Department.is_active == True
                    ).first()
                
                return department
        except Exception as e:
            logger.error(f"Error finding department: {e}")
            return None
    
    def find_available_officer(
        self, 
        department: Department, 
        severity_level: SeverityLevel
    ) -> Optional[Officer]:
        """Find an available officer in the department."""
        try:
            with get_sync_db() as db:
                # For critical issues, try to find supervisors first
                if severity_level == SeverityLevel.CRITICAL:
                    officer = db.query(Officer).filter(
                        Officer.department_id == department.id,
                        Officer.role.in_([OfficerRole.SUPERVISOR, OfficerRole.MANAGER]),
                        Officer.is_active == True,
                        Officer.is_available == True
                    ).first()
                    
                    if officer:
                        return officer
                
                # Find any available officer
                officer = db.query(Officer).filter(
                    Officer.department_id == department.id,
                    Officer.is_active == True,
                    Officer.is_available == True
                ).first()
                
                # If no available officers, assign to least loaded officer
                if not officer:
                    officer = db.query(Officer).filter(
                        Officer.department_id == department.id,
                        Officer.is_active == True
                    ).order_by(Officer.current_workload.asc()).first()
                
                return officer
        except Exception as e:
            logger.error(f"Error finding officer: {e}")
            return None
    
    def calculate_next_review_date(self, severity_level: SeverityLevel) -> datetime:
        """Calculate next review date based on severity."""
        sla_hours = self.sla_hours.get(severity_level, 168)
        
        # Review dates are typically 25% of SLA time
        review_hours = max(1, sla_hours // 4)
        return datetime.utcnow() + timedelta(hours=review_hours)
    
    def determine_notification_recipients(
        self, 
        severity_level: SeverityLevel,
        department: Department,
        assigned_officer: Optional[Officer]
    ) -> List[str]:
        """Determine who should be notified about the escalation."""
        recipients = []
        
        # Always notify the assigned officer
        if assigned_officer:
            recipients.append(assigned_officer.email)
        
        # For high severity, also notify department head
        if severity_level in [SeverityLevel.CRITICAL, SeverityLevel.HIGH]:
            if department.head_officer_id:
                try:
                    with get_sync_db() as db:
                        head_officer = db.query(Officer).filter(
                            Officer.id == department.head_officer_id
                        ).first()
                        if head_officer:
                            recipients.append(head_officer.email)
                except Exception as e:
                    logger.error(f"Error finding department head: {e}")
        
        # For critical issues, notify municipality administrators
        if severity_level == SeverityLevel.CRITICAL:
            try:
                with get_sync_db() as db:
                    managers = db.query(Officer).filter(
                        Officer.role == OfficerRole.MANAGER,
                        Officer.is_active == True
                    ).all()
                    for manager in managers:
                        recipients.append(manager.email)
            except Exception as e:
                logger.error(f"Error finding managers: {e}")
        
        return list(set(recipients))  # Remove duplicates
    
    def update_officer_workload(self, officer: Officer, increment: int = 1):
        """Update officer's current workload."""
        try:
            with get_sync_db() as db:
                officer.current_workload = (officer.current_workload or 0) + increment
                db.commit()
        except Exception as e:
            logger.error(f"Error updating officer workload: {e}")
    
    def escalate_complaint(self, request: EscalationRequest) -> EscalationResult:
        """Process complaint escalation and assignment."""
        try:
            logger.info(f"Processing escalation for complaint {request.complaint_id} "
                       f"with severity {request.severity_level.value}")
            
            # Find appropriate department
            department = self.find_appropriate_department(
                request.issue_type, 
                request.municipality_id
            )
            
            if not department:
                raise Exception(f"No suitable department found for issue type {request.issue_type}")
            
            # Find available officer
            assigned_officer = self.find_available_officer(department, request.severity_level)
            
            # Determine workflow type
            workflow_type = self.determine_workflow_type(request.severity_level)
            
            # Get SLA and priority
            sla_hours = self.sla_hours.get(request.severity_level, 168)
            priority_level = self.priority_levels.get(request.severity_level, 4)
            
            # Calculate next review date
            next_review_date = self.calculate_next_review_date(request.severity_level)
            
            # Determine notification recipients
            notification_recipients = self.determine_notification_recipients(
                request.severity_level, department, assigned_officer
            )
            
            # Update officer workload if assigned
            if assigned_officer:
                self.update_officer_workload(assigned_officer)
            
            # Generate escalation reason
            escalation_reason = self.generate_escalation_reason(
                request.severity_level, 
                request.issue_type,
                department.name,
                assigned_officer.name if assigned_officer else "Unassigned"
            )
            
            logger.info(f"Escalation completed for complaint {request.complaint_id}: "
                       f"department={department.name}, officer={assigned_officer.name if assigned_officer else 'None'}")
            
            return EscalationResult(
                complaint_id=request.complaint_id,
                assigned_department=department.name,
                assigned_officer=assigned_officer.name if assigned_officer else None,
                workflow_type=workflow_type,
                sla_hours=sla_hours,
                priority_level=priority_level,
                escalation_reason=escalation_reason,
                next_review_date=next_review_date,
                notification_recipients=notification_recipients
            )
            
        except Exception as e:
            logger.error(f"Error escalating complaint {request.complaint_id}: {e}")
            # Return default escalation
            return EscalationResult(
                complaint_id=request.complaint_id,
                assigned_department="General Services",
                assigned_officer=None,
                workflow_type="standard_workflow",
                sla_hours=168,  # 7 days default
                priority_level=4,
                escalation_reason=f"Escalation failed: {str(e)}. Using default assignment.",
                next_review_date=datetime.utcnow() + timedelta(days=7),
                notification_recipients=[]
            )
    
    def generate_escalation_reason(
        self, 
        severity_level: SeverityLevel,
        issue_type: str,
        department_name: str,
        officer_name: str
    ) -> str:
        """Generate human-readable escalation reason."""
        severity_descriptions = {
            SeverityLevel.CRITICAL: "CRITICAL - Requires immediate attention",
            SeverityLevel.HIGH: "HIGH PRIORITY - Urgent response needed",
            SeverityLevel.MEDIUM: "MEDIUM PRIORITY - Standard processing",
            SeverityLevel.LOW: "LOW PRIORITY - Routine maintenance"
        }
        
        severity_desc = severity_descriptions.get(severity_level, "Standard processing")
        
        reason_parts = [
            f"Complaint escalated as {severity_desc}",
            f"Issue Type: {issue_type.replace('_', ' ').title()}",
            f"Assigned to: {department_name}",
            f"Officer: {officer_name}",
        ]
        
        if severity_level == SeverityLevel.CRITICAL:
            reason_parts.append("⚠️ EMERGENCY RESPONSE ACTIVATED")
        elif severity_level == SeverityLevel.HIGH:
            reason_parts.append("🔥 Priority assignment with 24-hour SLA")
        
        return " | ".join(reason_parts)


# Global escalation engine instance
escalation_engine = EscalationEngine()