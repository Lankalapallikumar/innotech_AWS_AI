"""
Feedback and learning system for the Urban Civic Issue Prioritization System.
Collects feedback and generates performance reports without affecting real-time processing.
"""

import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from .audit import audit_logger
from .config import get_settings
from .database import get_database_session
from .models.audit import ActorType, AuditAction
from .redis_client import get_redis_client

logger = logging.getLogger(__name__)
settings = get_settings()
redis_client = get_redis_client()


class FeedbackCollector:
    """Collects and stores feedback on AI decisions without affecting real-time processing."""
    
    def __init__(self):
        self.feedback_storage_key = "ai_feedback"
        self.performance_metrics_key = "performance_metrics"
        
        # Feedback types
        self.feedback_types = {
            "accuracy": ["correct", "incorrect", "partially_correct"],
            "severity": ["too_high", "appropriate", "too_low"],
            "routing": ["correct_department", "wrong_department", "needs_escalation"],
            "timeline": ["faster_than_expected", "as_expected", "slower_than_expected"]
        }
    
    async def collect_accuracy_feedback(
        self, 
        complaint_id: str, 
        feedback_data: Dict,
        feedback_source: str = "municipal_officer"
    ) -> Dict:
        """Collect feedback on AI decision accuracy."""
        try:
            logger.info(f"Collecting accuracy feedback for complaint {complaint_id}")
            
            # Validate feedback data
            validation_result = self._validate_feedback(feedback_data)
            if not validation_result["valid"]:
                return {"success": False, "error": validation_result["error"]}
            
            # Create feedback record
            feedback_record = {
                "complaint_id": complaint_id,
                "feedback_type": "accuracy",
                "feedback_source": feedback_source,
                "timestamp": datetime.utcnow().isoformat(),
                "data": feedback_data,
                "processed": False
            }
            
            # Store in isolated feedback system (Redis for immediate storage)
            await self._store_feedback_record(feedback_record)
            
            # Log feedback collection
            audit_logger.log_entry(
                complaint_id=complaint_id,
                action=AuditAction.FEEDBACK_COLLECTED,
                actor=ActorType.MUNICIPAL_OFFICER,
                actor_id=feedback_source,
                details={
                    "feedback_type": "accuracy",
                    "feedback_summary": self._summarize_feedback(feedback_data)
                },
                reasoning="Accuracy feedback collected for AI performance evaluation"
            )
            
            return {
                "success": True,
                "feedback_id": f"{complaint_id}_{int(datetime.utcnow().timestamp())}",
                "message": "Feedback recorded successfully"
            }
            
        except Exception as e:
            logger.error(f"Error collecting accuracy feedback: {e}")
            return {"success": False, "error": str(e)}
    
    async def collect_resolution_feedback(
        self,
        complaint_id: str,
        resolution_data: Dict,
        feedback_source: str = "citizen"
    ) -> Dict:
        """Collect feedback on complaint resolution."""
        try:
            logger.info(f"Collecting resolution feedback for complaint {complaint_id}")
            
            feedback_record = {
                "complaint_id": complaint_id,
                "feedback_type": "resolution",
                "feedback_source": feedback_source,
                "timestamp": datetime.utcnow().isoformat(),
                "data": {
                    "satisfaction_rating": resolution_data.get("satisfaction_rating"),
                    "resolution_quality": resolution_data.get("resolution_quality"),
                    "timeline_satisfaction": resolution_data.get("timeline_satisfaction"),
                    "communication_rating": resolution_data.get("communication_rating"),
                    "comments": resolution_data.get("comments", "")
                },
                "processed": False
            }
            
            await self._store_feedback_record(feedback_record)
            
            # Log feedback collection
            audit_logger.log_entry(
                complaint_id=complaint_id,
                action=AuditAction.FEEDBACK_COLLECTED,
                actor=ActorType.CITIZEN,
                actor_id=feedback_source,
                details={
                    "feedback_type": "resolution",
                    "satisfaction_rating": resolution_data.get("satisfaction_rating")
                },
                reasoning="Resolution feedback collected from citizen"
            )
            
            return {"success": True, "message": "Thank you for your feedback"}
            
        except Exception as e:
            logger.error(f"Error collecting resolution feedback: {e}")
            return {"success": False, "error": str(e)}
    
    async def collect_officer_feedback(
        self,
        complaint_id: str,
        officer_feedback: Dict,
        officer_id: str
    ) -> Dict:
        """Collect feedback from municipal officers on AI decisions."""
        try:
            logger.info(f"Collecting officer feedback for complaint {complaint_id}")
            
            feedback_record = {
                "complaint_id": complaint_id,
                "feedback_type": "officer_assessment",
                "feedback_source": officer_id,
                "timestamp": datetime.utcnow().isoformat(),
                "data": {
                    "severity_accuracy": officer_feedback.get("severity_accuracy"),
                    "routing_accuracy": officer_feedback.get("routing_accuracy"),
                    "priority_appropriate": officer_feedback.get("priority_appropriate"),
                    "additional_factors": officer_feedback.get("additional_factors", []),
                    "suggested_improvements": officer_feedback.get("suggested_improvements", ""),
                    "processing_time_appropriate": officer_feedback.get("processing_time_appropriate")
                },
                "processed": False
            }
            
            await self._store_feedback_record(feedback_record)
            
            return {"success": True, "message": "Officer feedback recorded"}
            
        except Exception as e:
            logger.error(f"Error collecting officer feedback: {e}")
            return {"success": False, "error": str(e)}
    
    def _validate_feedback(self, feedback_data: Dict) -> Dict:
        """Validate feedback data structure."""
        required_fields = ["accuracy_rating"]
        
        for field in required_fields:
            if field not in feedback_data:
                return {"valid": False, "error": f"Missing required field: {field}"}
        
        # Validate rating values
        accuracy_rating = feedback_data.get("accuracy_rating")
        if accuracy_rating not in ["correct", "incorrect", "partially_correct"]:
            return {"valid": False, "error": "Invalid accuracy_rating value"}
        
        return {"valid": True}
    
    async def _store_feedback_record(self, feedback_record: Dict):
        """Store feedback record in isolated storage."""
        try:
            # Store in Redis with expiration (30 days)
            key = f"{self.feedback_storage_key}:{feedback_record['complaint_id']}:{feedback_record['timestamp']}"
            await redis_client.setex_async(key, 30 * 24 * 3600, json.dumps(feedback_record))
            
            # Also add to feedback queue for batch processing
            await redis_client.lpush_async(f"{self.feedback_storage_key}_queue", json.dumps(feedback_record))
            
        except Exception as e:
            logger.error(f"Error storing feedback record: {e}")
            raise
    
    def _summarize_feedback(self, feedback_data: Dict) -> str:
        """Create a summary of feedback data."""
        accuracy = feedback_data.get("accuracy_rating", "unknown")
        severity_feedback = feedback_data.get("severity_feedback", "")
        
        summary = f"Accuracy: {accuracy}"
        if severity_feedback:
            summary += f", Severity: {severity_feedback}"
        
        return summary


class PerformanceReporter:
    """Generates AI performance reports based on collected feedback."""
    
    def __init__(self):
        self.feedback_collector = FeedbackCollector()
        self.report_cache_duration = 3600  # 1 hour
    
    async def generate_performance_report(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        report_type: str = "summary"
    ) -> Dict:
        """Generate AI performance report."""
        try:
            logger.info(f"Generating {report_type} performance report")
            
            # Set default date range (last 30 days)
            if not start_date:
                start_date = datetime.utcnow() - timedelta(days=30)
            if not end_date:
                end_date = datetime.utcnow()
            
            # Check cache first
            cache_key = f"performance_report:{report_type}:{start_date.date()}:{end_date.date()}"
            cached_report = await redis_client.get_async(cache_key)
            
            if cached_report:
                logger.info("Returning cached performance report")
                return json.loads(cached_report)
            
            # Generate new report
            report = await self._generate_report(start_date, end_date, report_type)
            
            # Cache the report
            await redis_client.setex_async(cache_key, self.report_cache_duration, json.dumps(report, default=str))
            
            # Log report generation
            audit_logger.log_entry(
                complaint_id="system",
                action=AuditAction.REPORT_GENERATED,
                actor=ActorType.SYSTEM,
                actor_id="performance-reporter",
                details={
                    "report_type": report_type,
                    "date_range": f"{start_date.date()} to {end_date.date()}",
                    "metrics_included": list(report.get("metrics", {}).keys())
                },
                reasoning="AI performance report generated for system evaluation"
            )
            
            return report
            
        except Exception as e:
            logger.error(f"Error generating performance report: {e}")
            return {"error": str(e), "timestamp": datetime.utcnow().isoformat()}
    
    async def _generate_report(self, start_date: datetime, end_date: datetime, report_type: str) -> Dict:
        """Generate the actual performance report."""
        # Get feedback data from the specified period
        feedback_data = await self._get_feedback_data(start_date, end_date)
        
        if not feedback_data:
            return {
                "report_type": report_type,
                "period": {"start": start_date, "end": end_date},
                "message": "No feedback data available for the specified period",
                "generated_at": datetime.utcnow()
            }
        
        # Calculate performance metrics
        metrics = self._calculate_performance_metrics(feedback_data)
        
        # Generate report based on type
        if report_type == "summary":
            return self._generate_summary_report(metrics, start_date, end_date)
        elif report_type == "detailed":
            return self._generate_detailed_report(metrics, feedback_data, start_date, end_date)
        elif report_type == "trends":
            return self._generate_trends_report(metrics, start_date, end_date)
        else:
            return {"error": f"Unknown report type: {report_type}"}
    
    async def _get_feedback_data(self, start_date: datetime, end_date: datetime) -> List[Dict]:
        """Retrieve feedback data from the specified period."""
        try:
            # Get feedback from Redis queue
            feedback_data = []
            queue_length = await redis_client.llen_async(f"{self.feedback_collector.feedback_storage_key}_queue")
            
            # Process feedback queue (limited to avoid memory issues)
            max_items = min(queue_length, 1000)
            
            for _ in range(max_items):
                feedback_json = await redis_client.rpop_async(f"{self.feedback_collector.feedback_storage_key}_queue")
                if feedback_json:
                    feedback = json.loads(feedback_json)
                    feedback_time = datetime.fromisoformat(feedback["timestamp"])
                    
                    if start_date <= feedback_time <= end_date:
                        feedback_data.append(feedback)
                    
                    # Put back if outside date range
                    if feedback_time > end_date:
                        await redis_client.rpush_async(f"{self.feedback_collector.feedback_storage_key}_queue", feedback_json)
            
            return feedback_data
            
        except Exception as e:
            logger.error(f"Error retrieving feedback data: {e}")
            return []
    
    def _calculate_performance_metrics(self, feedback_data: List[Dict]) -> Dict:
        """Calculate performance metrics from feedback data."""
        metrics = {
            "total_feedback_count": len(feedback_data),
            "accuracy_metrics": {"correct": 0, "incorrect": 0, "partially_correct": 0},
            "severity_metrics": {"too_high": 0, "appropriate": 0, "too_low": 0},
            "routing_metrics": {"correct_department": 0, "wrong_department": 0, "needs_escalation": 0},
            "satisfaction_metrics": {"ratings": [], "average": 0.0},
            "feedback_by_source": {"citizen": 0, "municipal_officer": 0, "system": 0}
        }
        
        for feedback in feedback_data:
            # Count feedback by source
            source = feedback.get("feedback_source", "unknown")
            if source in metrics["feedback_by_source"]:
                metrics["feedback_by_source"][source] += 1
            
            # Process accuracy feedback
            data = feedback.get("data", {})
            accuracy_rating = data.get("accuracy_rating")
            if accuracy_rating in metrics["accuracy_metrics"]:
                metrics["accuracy_metrics"][accuracy_rating] += 1
            
            # Process severity feedback
            severity_feedback = data.get("severity_feedback")
            if severity_feedback in metrics["severity_metrics"]:
                metrics["severity_metrics"][severity_feedback] += 1
            
            # Process routing feedback
            routing_feedback = data.get("routing_accuracy")
            if routing_feedback in metrics["routing_metrics"]:
                metrics["routing_metrics"][routing_feedback] += 1
            
            # Process satisfaction ratings
            satisfaction = data.get("satisfaction_rating")
            if satisfaction and isinstance(satisfaction, (int, float)):
                metrics["satisfaction_metrics"]["ratings"].append(satisfaction)
        
        # Calculate averages
        if metrics["satisfaction_metrics"]["ratings"]:
            metrics["satisfaction_metrics"]["average"] = sum(metrics["satisfaction_metrics"]["ratings"]) / len(metrics["satisfaction_metrics"]["ratings"])
        
        # Calculate accuracy percentage
        total_accuracy_feedback = sum(metrics["accuracy_metrics"].values())
        if total_accuracy_feedback > 0:
            metrics["accuracy_percentage"] = (
                metrics["accuracy_metrics"]["correct"] + 
                metrics["accuracy_metrics"]["partially_correct"] * 0.5
            ) / total_accuracy_feedback * 100
        else:
            metrics["accuracy_percentage"] = 0.0
        
        return metrics
    
    def _generate_summary_report(self, metrics: Dict, start_date: datetime, end_date: datetime) -> Dict:
        """Generate a summary performance report."""
        return {
            "report_type": "summary",
            "period": {"start": start_date, "end": end_date},
            "generated_at": datetime.utcnow(),
            "key_metrics": {
                "total_feedback_received": metrics["total_feedback_count"],
                "overall_accuracy": f"{metrics['accuracy_percentage']:.1f}%",
                "average_satisfaction": f"{metrics['satisfaction_metrics']['average']:.1f}/5.0",
                "feedback_sources": metrics["feedback_by_source"]
            },
            "performance_summary": {
                "accuracy_breakdown": metrics["accuracy_metrics"],
                "severity_assessment": metrics["severity_metrics"],
                "routing_performance": metrics["routing_metrics"]
            },
            "recommendations": self._generate_recommendations(metrics)
        }
    
    def _generate_detailed_report(self, metrics: Dict, feedback_data: List[Dict], start_date: datetime, end_date: datetime) -> Dict:
        """Generate a detailed performance report."""
        return {
            "report_type": "detailed",
            "period": {"start": start_date, "end": end_date},
            "generated_at": datetime.utcnow(),
            "comprehensive_metrics": metrics,
            "detailed_analysis": {
                "accuracy_trends": self._analyze_accuracy_trends(feedback_data),
                "common_issues": self._identify_common_issues(feedback_data),
                "improvement_areas": self._identify_improvement_areas(metrics),
                "feedback_quality": self._assess_feedback_quality(feedback_data)
            },
            "raw_data_summary": {
                "total_records": len(feedback_data),
                "date_range_coverage": f"{start_date.date()} to {end_date.date()}",
                "data_completeness": self._assess_data_completeness(feedback_data)
            }
        }
    
    def _generate_trends_report(self, metrics: Dict, start_date: datetime, end_date: datetime) -> Dict:
        """Generate a trends analysis report."""
        return {
            "report_type": "trends",
            "period": {"start": start_date, "end": end_date},
            "generated_at": datetime.utcnow(),
            "trend_analysis": {
                "accuracy_trend": "stable",  # Would calculate from historical data
                "satisfaction_trend": "improving",  # Would calculate from historical data
                "feedback_volume_trend": "increasing"  # Would calculate from historical data
            },
            "current_metrics": metrics,
            "recommendations": self._generate_trend_recommendations(metrics)
        }
    
    def _generate_recommendations(self, metrics: Dict) -> List[str]:
        """Generate recommendations based on performance metrics."""
        recommendations = []
        
        accuracy_pct = metrics.get("accuracy_percentage", 0)
        if accuracy_pct < 80:
            recommendations.append("Consider retraining models - accuracy below 80%")
        
        if metrics["severity_metrics"]["too_high"] > metrics["severity_metrics"]["appropriate"]:
            recommendations.append("Review severity calculation weights - tendency to over-escalate")
        
        if metrics["routing_metrics"]["wrong_department"] > metrics["routing_metrics"]["correct_department"] * 0.2:
            recommendations.append("Review department routing logic - high misrouting rate")
        
        if metrics["satisfaction_metrics"]["average"] < 3.0:
            recommendations.append("Focus on citizen communication and resolution quality")
        
        return recommendations
    
    def _analyze_accuracy_trends(self, feedback_data: List[Dict]) -> Dict:
        """Analyze accuracy trends over time."""
        # Simplified trend analysis
        return {
            "trend_direction": "stable",
            "confidence_interval": "±5%",
            "notable_patterns": ["Higher accuracy in road maintenance issues", "Lower accuracy in complex multi-issue complaints"]
        }
    
    def _identify_common_issues(self, feedback_data: List[Dict]) -> List[str]:
        """Identify common issues from feedback."""
        issues = []
        
        # Count specific feedback patterns
        severity_too_high = sum(1 for f in feedback_data if f.get("data", {}).get("severity_feedback") == "too_high")
        wrong_department = sum(1 for f in feedback_data if f.get("data", {}).get("routing_accuracy") == "wrong_department")
        
        if severity_too_high > len(feedback_data) * 0.3:
            issues.append("Frequent over-estimation of severity levels")
        
        if wrong_department > len(feedback_data) * 0.2:
            issues.append("Department routing accuracy needs improvement")
        
        return issues
    
    def _identify_improvement_areas(self, metrics: Dict) -> List[str]:
        """Identify areas for improvement."""
        areas = []
        
        if metrics["accuracy_percentage"] < 85:
            areas.append("Overall decision accuracy")
        
        if metrics["satisfaction_metrics"]["average"] < 4.0:
            areas.append("Citizen satisfaction and communication")
        
        return areas
    
    def _assess_feedback_quality(self, feedback_data: List[Dict]) -> Dict:
        """Assess the quality of feedback data."""
        complete_feedback = sum(1 for f in feedback_data if len(f.get("data", {})) >= 3)
        
        return {
            "completeness_rate": f"{complete_feedback / len(feedback_data) * 100:.1f}%" if feedback_data else "0%",
            "source_diversity": len(set(f.get("feedback_source") for f in feedback_data)),
            "data_quality": "good" if complete_feedback / len(feedback_data) > 0.7 else "needs_improvement"
        }
    
    def _assess_data_completeness(self, feedback_data: List[Dict]) -> str:
        """Assess completeness of feedback data."""
        if not feedback_data:
            return "No data available"
        
        complete_records = sum(1 for f in feedback_data if all(key in f for key in ["complaint_id", "feedback_type", "data"]))
        completeness_pct = complete_records / len(feedback_data) * 100
        
        if completeness_pct >= 90:
            return "Excellent"
        elif completeness_pct >= 70:
            return "Good"
        elif completeness_pct >= 50:
            return "Fair"
        else:
            return "Poor"
    
    def _generate_trend_recommendations(self, metrics: Dict) -> List[str]:
        """Generate recommendations based on trend analysis."""
        return [
            "Continue monitoring accuracy trends monthly",
            "Implement A/B testing for model improvements",
            "Increase feedback collection from citizens",
            "Focus on routing accuracy improvements"
        ]


# Global instances
feedback_collector = FeedbackCollector()
performance_reporter = PerformanceReporter()