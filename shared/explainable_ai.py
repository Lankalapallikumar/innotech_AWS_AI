"""
Explainable AI utilities for the Urban Civic Issue Prioritization System.
Provides stakeholder-specific explanations for AI decisions.
"""

import logging
from datetime import datetime
from typing import Dict, List, Optional

from .audit import audit_logger
from .config import get_settings
from .models.audit import ActorType, AuditAction

logger = logging.getLogger(__name__)
settings = get_settings()


class ExplanationGenerator:
    """Generates stakeholder-specific explanations for AI decisions."""
    
    def __init__(self):
        self.confidence_threshold = settings.ai.confidence_threshold
        
        # Explanation templates for different stakeholders
        self.citizen_templates = {
            "severity": "Your complaint has been classified as {severity} priority based on {main_factors}.",
            "routing": "Your complaint has been assigned to the {department} department because {reason}.",
            "timeline": "Based on the priority level and current workload, we estimate resolution within {timeframe}."
        }
        
        self.authority_templates = {
            "severity": "Severity: {severity} (confidence: {confidence}%). Key factors: {detailed_factors}",
            "routing": "Routed to {department} based on issue type '{issue_type}' and location risk level {risk_level}.",
            "analysis": "Analysis results: Image confidence {image_conf}%, Voice urgency {voice_urgency}, Location risk {location_risk}"
        }
        
        self.auditor_templates = {
            "full_decision": "Complete decision trail: {decision_steps}",
            "model_details": "Models used: {models}. Weights: {weights}. Thresholds: {thresholds}",
            "data_sources": "Input data: {data_summary}. Processing time: {processing_time}ms"
        }
    
    def generate_citizen_explanation(self, decision_data: Dict) -> Dict:
        """Generate simplified explanation for citizens."""
        try:
            severity = decision_data.get("severity", "medium").upper()
            confidence = decision_data.get("confidence", 0.0)
            
            # Identify main contributing factors in simple terms
            main_factors = self._get_citizen_friendly_factors(decision_data)
            
            # Generate explanation text
            explanation = {
                "summary": f"Your complaint has been classified as {severity} priority.",
                "reasoning": self.citizen_templates["severity"].format(
                    severity=severity,
                    main_factors=main_factors
                ),
                "next_steps": self._get_citizen_next_steps(decision_data),
                "estimated_timeline": self._get_estimated_timeline(severity),
                "contact_info": self._get_contact_information(decision_data)
            }
            
            # Add low confidence warning if needed
            if confidence < self.confidence_threshold:
                explanation["notice"] = "This assessment will be reviewed by our staff to ensure accuracy."
            
            # Log explanation generation
            audit_logger.log_entry(
                complaint_id=decision_data.get("complaint_id", "unknown"),
                action=AuditAction.EXPLANATION_GENERATED,
                actor=ActorType.SYSTEM,
                actor_id="explanation-generator",
                details={
                    "stakeholder": "citizen",
                    "explanation_type": "simplified",
                    "confidence": confidence
                },
                reasoning="Generated citizen-friendly explanation"
            )
            
            return explanation
            
        except Exception as e:
            logger.error(f"Error generating citizen explanation: {e}")
            return {
                "summary": "Your complaint has been received and is being processed.",
                "reasoning": "We are analyzing your complaint using our automated system.",
                "next_steps": "You will receive updates as your complaint is processed.",
                "error": "Detailed explanation temporarily unavailable"
            }
    
    def generate_authority_explanation(self, decision_data: Dict) -> Dict:
        """Generate detailed explanation for municipal authorities."""
        try:
            severity = decision_data.get("severity", "medium")
            confidence = decision_data.get("confidence", 0.0)
            
            # Get detailed analysis results
            analysis_results = decision_data.get("analysis_results", {})
            
            explanation = {
                "severity_assessment": {
                    "level": severity.upper(),
                    "confidence": f"{confidence:.1%}",
                    "contributing_factors": self._get_detailed_factors(decision_data),
                    "weight_breakdown": self._get_weight_breakdown(decision_data)
                },
                "routing_decision": {
                    "assigned_department": decision_data.get("assigned_department"),
                    "routing_reason": self._get_routing_reasoning(decision_data),
                    "alternative_departments": decision_data.get("alternative_departments", [])
                },
                "analysis_details": {
                    "image_analysis": analysis_results.get("image", {}),
                    "voice_analysis": analysis_results.get("voice", {}),
                    "location_analysis": analysis_results.get("location", {}),
                    "frequency_analysis": analysis_results.get("frequency", {})
                },
                "recommendations": self._get_authority_recommendations(decision_data),
                "quality_indicators": self._get_quality_indicators(decision_data)
            }
            
            # Add manual review flag if confidence is low
            if confidence < self.confidence_threshold:
                explanation["manual_review_required"] = True
                explanation["review_reason"] = f"Confidence ({confidence:.1%}) below threshold ({self.confidence_threshold:.1%})"
            
            # Log explanation generation
            audit_logger.log_entry(
                complaint_id=decision_data.get("complaint_id", "unknown"),
                action=AuditAction.EXPLANATION_GENERATED,
                actor=ActorType.SYSTEM,
                actor_id="explanation-generator",
                details={
                    "stakeholder": "authority",
                    "explanation_type": "detailed",
                    "confidence": confidence,
                    "manual_review_flagged": confidence < self.confidence_threshold
                },
                reasoning="Generated detailed explanation for municipal authority"
            )
            
            return explanation
            
        except Exception as e:
            logger.error(f"Error generating authority explanation: {e}")
            return {
                "error": "Detailed explanation generation failed",
                "basic_info": {
                    "severity": decision_data.get("severity", "unknown"),
                    "confidence": decision_data.get("confidence", 0.0)
                }
            }
    
    def generate_auditor_explanation(self, decision_data: Dict) -> Dict:
        """Generate complete decision log for auditors."""
        try:
            explanation = {
                "decision_metadata": {
                    "complaint_id": decision_data.get("complaint_id"),
                    "timestamp": decision_data.get("timestamp", datetime.utcnow().isoformat()),
                    "system_version": settings.service_version,
                    "processing_time_ms": decision_data.get("processing_time_ms", 0)
                },
                "complete_decision_trail": self._get_complete_decision_trail(decision_data),
                "model_information": {
                    "models_used": decision_data.get("models_used", []),
                    "model_versions": decision_data.get("model_versions", {}),
                    "confidence_thresholds": {
                        "image_analysis": 0.7,
                        "voice_analysis": 0.6,
                        "location_analysis": 0.8,
                        "overall_decision": self.confidence_threshold
                    }
                },
                "input_data_summary": self._get_input_data_summary(decision_data),
                "algorithmic_details": {
                    "severity_calculation": decision_data.get("severity_calculation", {}),
                    "routing_algorithm": decision_data.get("routing_algorithm", {}),
                    "weight_assignments": decision_data.get("weight_assignments", {})
                },
                "quality_assurance": {
                    "data_validation_results": decision_data.get("validation_results", {}),
                    "anomaly_detection": decision_data.get("anomaly_flags", []),
                    "bias_indicators": decision_data.get("bias_indicators", {})
                },
                "compliance_information": {
                    "data_retention_policy": "Audio deleted after processing, images retained 30 days",
                    "privacy_measures": "PII anonymized, location data aggregated",
                    "audit_trail_retention": "Complete logs retained 7 years"
                }
            }
            
            # Log explanation generation
            audit_logger.log_entry(
                complaint_id=decision_data.get("complaint_id", "unknown"),
                action=AuditAction.EXPLANATION_GENERATED,
                actor=ActorType.SYSTEM,
                actor_id="explanation-generator",
                details={
                    "stakeholder": "auditor",
                    "explanation_type": "complete",
                    "includes_compliance_info": True
                },
                reasoning="Generated complete audit trail for compliance review"
            )
            
            return explanation
            
        except Exception as e:
            logger.error(f"Error generating auditor explanation: {e}")
            return {
                "error": "Complete explanation generation failed",
                "complaint_id": decision_data.get("complaint_id"),
                "timestamp": datetime.utcnow().isoformat()
            }
    
    def _get_citizen_friendly_factors(self, decision_data: Dict) -> str:
        """Convert technical factors to citizen-friendly language."""
        factors = []
        
        analysis_results = decision_data.get("analysis_results", {})
        
        # Image analysis factors
        if analysis_results.get("image", {}).get("damage_level") == "high":
            factors.append("visible damage in your photo")
        elif analysis_results.get("image", {}).get("issue_type"):
            factors.append("the type of issue shown in your photo")
        
        # Voice analysis factors
        voice_urgency = analysis_results.get("voice", {}).get("urgency_level")
        if voice_urgency == "high":
            factors.append("urgent language in your description")
        elif voice_urgency == "medium":
            factors.append("your description of the problem")
        
        # Location factors
        location_risk = analysis_results.get("location", {}).get("risk_level")
        if location_risk == "high":
            factors.append("the location being in a high-priority area")
        elif location_risk == "medium":
            factors.append("the location of the issue")
        
        # Frequency factors
        if analysis_results.get("frequency", {}).get("similar_complaints", 0) > 3:
            factors.append("multiple similar complaints in the area")
        
        return ", ".join(factors) if factors else "our standard assessment criteria"
    
    def _get_detailed_factors(self, decision_data: Dict) -> List[Dict]:
        """Get detailed contributing factors for authorities."""
        factors = []
        analysis_results = decision_data.get("analysis_results", {})
        
        # Image analysis contribution
        image_data = analysis_results.get("image", {})
        if image_data:
            factors.append({
                "category": "Image Analysis",
                "confidence": image_data.get("confidence", 0.0),
                "contribution": image_data.get("severity_contribution", 0.0),
                "details": {
                    "issue_type": image_data.get("issue_type"),
                    "damage_level": image_data.get("damage_level"),
                    "quality_score": image_data.get("quality_score")
                }
            })
        
        # Voice analysis contribution
        voice_data = analysis_results.get("voice", {})
        if voice_data:
            factors.append({
                "category": "Voice Analysis",
                "confidence": voice_data.get("confidence", 0.0),
                "contribution": voice_data.get("severity_contribution", 0.0),
                "details": {
                    "urgency_level": voice_data.get("urgency_level"),
                    "sentiment_score": voice_data.get("sentiment_score"),
                    "keywords_detected": voice_data.get("urgency_keywords", [])
                }
            })
        
        # Location analysis contribution
        location_data = analysis_results.get("location", {})
        if location_data:
            factors.append({
                "category": "Location Analysis",
                "confidence": location_data.get("confidence", 0.0),
                "contribution": location_data.get("severity_contribution", 0.0),
                "details": {
                    "risk_level": location_data.get("risk_level"),
                    "area_type": location_data.get("area_type"),
                    "population_density": location_data.get("population_density")
                }
            })
        
        return factors
    
    def _get_weight_breakdown(self, decision_data: Dict) -> Dict:
        """Get the weight breakdown used in severity calculation."""
        return decision_data.get("weight_assignments", {
            "image_analysis": 0.4,
            "voice_analysis": 0.3,
            "location_analysis": 0.2,
            "frequency_analysis": 0.1
        })
    
    def _get_routing_reasoning(self, decision_data: Dict) -> str:
        """Get reasoning for department routing decision."""
        issue_type = decision_data.get("issue_type", "unknown")
        location_risk = decision_data.get("analysis_results", {}).get("location", {}).get("risk_level", "medium")
        
        routing_reasons = {
            "road_maintenance": "Road maintenance issues are handled by the Public Works Department",
            "garbage_collection": "Waste management issues are assigned to the Sanitation Department",
            "water_issues": "Water-related problems are managed by the Water Utilities Department",
            "streetlight": "Lighting issues are handled by the Electrical Services Department",
            "drainage": "Drainage problems are assigned to the Storm Water Management Department"
        }
        
        base_reason = routing_reasons.get(issue_type, "Issue type and location analysis determined appropriate department")
        
        if location_risk == "high":
            base_reason += " with high priority due to critical location"
        
        return base_reason
    
    def _get_authority_recommendations(self, decision_data: Dict) -> List[str]:
        """Get recommendations for municipal authorities."""
        recommendations = []
        
        confidence = decision_data.get("confidence", 0.0)
        severity = decision_data.get("severity", "medium")
        
        if confidence < self.confidence_threshold:
            recommendations.append("Manual review recommended due to low AI confidence")
        
        if severity == "critical":
            recommendations.append("Immediate response required - dispatch within 2 hours")
            recommendations.append("Consider media monitoring for public attention")
        elif severity == "high":
            recommendations.append("Priority response - target resolution within 24 hours")
        
        # Check for similar complaints
        similar_count = decision_data.get("analysis_results", {}).get("frequency", {}).get("similar_complaints", 0)
        if similar_count > 5:
            recommendations.append(f"Pattern detected: {similar_count} similar complaints in area - consider systematic solution")
        
        return recommendations
    
    def _get_quality_indicators(self, decision_data: Dict) -> Dict:
        """Get quality indicators for the decision."""
        analysis_results = decision_data.get("analysis_results", {})
        
        return {
            "overall_confidence": decision_data.get("confidence", 0.0),
            "data_quality": {
                "image_quality": analysis_results.get("image", {}).get("quality_score", 0.0),
                "audio_quality": analysis_results.get("voice", {}).get("quality_score", 0.0),
                "location_accuracy": analysis_results.get("location", {}).get("accuracy_score", 0.0)
            },
            "processing_metrics": {
                "processing_time_ms": decision_data.get("processing_time_ms", 0),
                "models_agreement": decision_data.get("models_agreement", 0.0)
            }
        }
    
    def _get_citizen_next_steps(self, decision_data: Dict) -> List[str]:
        """Get next steps information for citizens."""
        severity = decision_data.get("severity", "medium")
        
        next_steps = [
            "Your complaint has been logged in our system",
            "You will receive updates via your preferred contact method"
        ]
        
        if severity == "critical":
            next_steps.append("Emergency response has been initiated")
        elif severity == "high":
            next_steps.append("Your complaint has been marked as high priority")
        
        next_steps.append("You can check the status of your complaint anytime using your complaint ID")
        
        return next_steps
    
    def _get_estimated_timeline(self, severity: str) -> str:
        """Get estimated resolution timeline based on severity."""
        timelines = {
            "critical": "2-4 hours",
            "high": "24-48 hours",
            "medium": "3-7 days",
            "low": "1-2 weeks"
        }
        return timelines.get(severity.lower(), "3-7 days")
    
    def _get_contact_information(self, decision_data: Dict) -> Dict:
        """Get relevant contact information."""
        department = decision_data.get("assigned_department", "General Services")
        
        return {
            "department": department,
            "phone": "311",
            "email": "complaints@city.gov",
            "hours": "Monday-Friday 8AM-5PM"
        }
    
    def _get_complete_decision_trail(self, decision_data: Dict) -> List[Dict]:
        """Get complete decision trail for auditors."""
        trail = []
        
        # Input validation step
        trail.append({
            "step": 1,
            "process": "Input Validation",
            "timestamp": decision_data.get("validation_timestamp"),
            "result": "Passed" if decision_data.get("validation_passed") else "Failed",
            "details": decision_data.get("validation_results", {})
        })
        
        # Analysis steps
        analysis_results = decision_data.get("analysis_results", {})
        step = 2
        
        for analysis_type in ["image", "voice", "location", "frequency"]:
            if analysis_type in analysis_results:
                trail.append({
                    "step": step,
                    "process": f"{analysis_type.title()} Analysis",
                    "timestamp": analysis_results[analysis_type].get("timestamp"),
                    "result": analysis_results[analysis_type].get("result"),
                    "confidence": analysis_results[analysis_type].get("confidence"),
                    "details": analysis_results[analysis_type]
                })
                step += 1
        
        # Severity calculation
        trail.append({
            "step": step,
            "process": "Severity Calculation",
            "timestamp": decision_data.get("severity_timestamp"),
            "result": decision_data.get("severity"),
            "confidence": decision_data.get("confidence"),
            "details": decision_data.get("severity_calculation", {})
        })
        
        return trail
    
    def _get_input_data_summary(self, decision_data: Dict) -> Dict:
        """Get summary of input data for auditors."""
        return {
            "complaint_id": decision_data.get("complaint_id"),
            "submission_method": decision_data.get("submission_method", "unknown"),
            "data_types": decision_data.get("data_types", []),
            "file_sizes": decision_data.get("file_sizes", {}),
            "location_provided": bool(decision_data.get("latitude") and decision_data.get("longitude")),
            "description_length": len(decision_data.get("description", "")),
            "timestamp": decision_data.get("timestamp")
        }


class LowConfidenceHandler:
    """Handles cases where AI confidence is below threshold."""
    
    def __init__(self):
        self.confidence_threshold = settings.ai.confidence_threshold
        self.manual_review_queue = "manual_review_queue"
    
    def check_confidence_and_flag(self, decision_data: Dict) -> Dict:
        """Check confidence level and flag for manual review if needed."""
        confidence = decision_data.get("confidence", 0.0)
        
        if confidence < self.confidence_threshold:
            return self._flag_for_manual_review(decision_data, confidence)
        
        return {"manual_review_required": False, "confidence_sufficient": True}
    
    def _flag_for_manual_review(self, decision_data: Dict, confidence: float) -> Dict:
        """Flag complaint for manual review."""
        try:
            complaint_id = decision_data.get("complaint_id")
            
            # Log manual review flag
            audit_logger.log_entry(
                complaint_id=complaint_id,
                action=AuditAction.MANUAL_REVIEW_FLAGGED,
                actor=ActorType.SYSTEM,
                actor_id="confidence-checker",
                details={
                    "confidence": confidence,
                    "threshold": self.confidence_threshold,
                    "reason": "AI confidence below threshold"
                },
                reasoning=f"Flagged for manual review: confidence {confidence:.1%} < threshold {self.confidence_threshold:.1%}"
            )
            
            return {
                "manual_review_required": True,
                "confidence_sufficient": False,
                "review_reason": f"AI confidence ({confidence:.1%}) below threshold ({self.confidence_threshold:.1%})",
                "priority": "high" if decision_data.get("severity") in ["critical", "high"] else "normal"
            }
            
        except Exception as e:
            logger.error(f"Error flagging for manual review: {e}")
            return {"manual_review_required": True, "error": str(e)}


# Global instances
explanation_generator = ExplanationGenerator()
low_confidence_handler = LowConfidenceHandler()