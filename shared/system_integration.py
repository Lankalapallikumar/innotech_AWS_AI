"""
System integration utilities for the Urban Civic Issue Prioritization System.
Coordinates communication between all microservices.
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional

import httpx

from .audit import audit_logger
from .config import get_settings
from .models.audit import ActorType, AuditAction
from .redis_client import get_redis_client

logger = logging.getLogger(__name__)
settings = get_settings()
redis_client = get_redis_client()


class ServiceRegistry:
    """Service discovery and health monitoring for microservices."""
    
    def __init__(self):
        self.services = {
            "api-gateway": {"host": "localhost", "port": 8000, "health_endpoint": "/health"},
            "complaint-ingestion": {"host": "localhost", "port": 8001, "health_endpoint": "/health"},
            "image-analysis": {"host": "localhost", "port": 8002, "health_endpoint": "/health"},
            "voice-processing": {"host": "localhost", "port": 8003, "health_endpoint": "/health"},
            "location-analysis": {"host": "localhost", "port": 8004, "health_endpoint": "/health"},
            "severity-calculator": {"host": "localhost", "port": 8005, "health_endpoint": "/health"},
            "escalation-engine": {"host": "localhost", "port": 8006, "health_endpoint": "/health"},
            "notification-service": {"host": "localhost", "port": 8007, "health_endpoint": "/health"},
            "audit-service": {"host": "localhost", "port": 8008, "health_endpoint": "/health"},
            "integration-service": {"host": "localhost", "port": 8009, "health_endpoint": "/health"}
        }
        self.timeout = 5
    
    def get_service_url(self, service_name: str) -> str:
        """Get the base URL for a service."""
        if service_name not in self.services:
            raise ValueError(f"Unknown service: {service_name}")
        
        service = self.services[service_name]
        return f"http://{service['host']}:{service['port']}"
    
    async def check_service_health(self, service_name: str) -> Dict:
        """Check the health of a specific service."""
        try:
            service_url = self.get_service_url(service_name)
            health_endpoint = self.services[service_name]["health_endpoint"]
            
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(f"{service_url}{health_endpoint}")
                response.raise_for_status()
                
                return {
                    "service": service_name,
                    "status": "healthy",
                    "response_time_ms": response.elapsed.total_seconds() * 1000,
                    "details": response.json()
                }
                
        except Exception as e:
            logger.error(f"Health check failed for {service_name}: {e}")
            return {
                "service": service_name,
                "status": "unhealthy",
                "error": str(e)
            }
    
    async def check_all_services_health(self) -> Dict:
        """Check the health of all services."""
        logger.info("Checking health of all services")
        
        health_checks = []
        for service_name in self.services.keys():
            health_checks.append(self.check_service_health(service_name))
        
        results = await asyncio.gather(*health_checks, return_exceptions=True)
        
        healthy_services = []
        unhealthy_services = []
        
        for result in results:
            if isinstance(result, Exception):
                unhealthy_services.append({"service": "unknown", "error": str(result)})
            elif result["status"] == "healthy":
                healthy_services.append(result)
            else:
                unhealthy_services.append(result)
        
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "total_services": len(self.services),
            "healthy_count": len(healthy_services),
            "unhealthy_count": len(unhealthy_services),
            "overall_status": "healthy" if len(unhealthy_services) == 0 else "degraded",
            "healthy_services": healthy_services,
            "unhealthy_services": unhealthy_services
        }


class ComplaintProcessor:
    """Orchestrates the complete complaint processing workflow."""
    
    def __init__(self):
        self.service_registry = ServiceRegistry()
        self.processing_timeout = 300  # 5 minutes
    
    async def process_complaint_end_to_end(self, complaint_data: Dict) -> Dict:
        """Process a complaint through the complete pipeline."""
        try:
            complaint_id = complaint_data.get("complaint_id")
            logger.info(f"Starting end-to-end processing for complaint {complaint_id}")
            
            processing_start = datetime.utcnow()
            
            # Log start of processing
            audit_logger.log_entry(
                complaint_id=complaint_id,
                action=AuditAction.PROCESSING_STARTED,
                actor=ActorType.SYSTEM,
                actor_id="complaint-processor",
                details={"processing_type": "end_to_end"},
                reasoning="Starting complete complaint processing workflow"
            )
            
            # Step 1: Validate and ingest complaint
            ingestion_result = await self._call_service(
                "complaint-ingestion",
                "/process",
                complaint_data
            )
            
            if not ingestion_result.get("success"):
                raise Exception(f"Ingestion failed: {ingestion_result.get('error')}")
            
            # Step 2: Analyze images (if present)
            analysis_results = {}
            if complaint_data.get("images"):
                image_analysis = await self._call_service(
                    "image-analysis",
                    "/analyze",
                    {"complaint_id": complaint_id, "images": complaint_data["images"]}
                )
                analysis_results["image"] = image_analysis
            
            # Step 3: Process voice (if present)
            if complaint_data.get("audio"):
                voice_analysis = await self._call_service(
                    "voice-processing",
                    "/process",
                    {"complaint_id": complaint_id, "audio": complaint_data["audio"]}
                )
                analysis_results["voice"] = voice_analysis
            
            # Step 4: Analyze location
            if complaint_data.get("latitude") and complaint_data.get("longitude"):
                location_analysis = await self._call_service(
                    "location-analysis",
                    "/analyze",
                    {
                        "complaint_id": complaint_id,
                        "latitude": complaint_data["latitude"],
                        "longitude": complaint_data["longitude"]
                    }
                )
                analysis_results["location"] = location_analysis
            
            # Step 5: Calculate severity
            severity_result = await self._call_service(
                "severity-calculator",
                "/calculate",
                {
                    "complaint_id": complaint_id,
                    "analysis_results": analysis_results,
                    "complaint_data": complaint_data
                }
            )
            
            # Step 6: Route and escalate
            escalation_result = await self._call_service(
                "escalation-engine",
                "/route",
                {
                    "complaint_id": complaint_id,
                    "severity": severity_result.get("severity"),
                    "analysis_results": analysis_results,
                    "complaint_data": complaint_data
                }
            )
            
            # Step 7: Send notifications
            notification_result = await self._call_service(
                "notification-service",
                "/notify",
                {
                    "complaint_id": complaint_id,
                    "severity": severity_result.get("severity"),
                    "assigned_department": escalation_result.get("assigned_department"),
                    "citizen_contact": complaint_data.get("contact_info")
                }
            )
            
            # Step 8: Create municipal ticket (if integration enabled)
            municipal_result = None
            if settings.integration.enable_municipal_integration:
                municipal_result = await self._call_service(
                    "integration-service",
                    "/create-ticket",
                    {
                        "complaint_id": complaint_id,
                        "severity": severity_result.get("severity"),
                        "analysis_results": analysis_results,
                        "assigned_department": escalation_result.get("assigned_department")
                    }
                )
            
            processing_end = datetime.utcnow()
            processing_time = (processing_end - processing_start).total_seconds()
            
            # Compile final result
            final_result = {
                "success": True,
                "complaint_id": complaint_id,
                "processing_time_seconds": processing_time,
                "severity": severity_result.get("severity"),
                "assigned_department": escalation_result.get("assigned_department"),
                "assigned_officer": escalation_result.get("assigned_officer"),
                "municipal_ticket_id": municipal_result.get("municipal_ticket_id") if municipal_result else None,
                "analysis_summary": {
                    "image_analysis": analysis_results.get("image", {}).get("summary"),
                    "voice_analysis": analysis_results.get("voice", {}).get("summary"),
                    "location_analysis": analysis_results.get("location", {}).get("summary")
                },
                "next_steps": escalation_result.get("next_steps", []),
                "estimated_resolution": escalation_result.get("estimated_resolution")
            }
            
            # Log successful completion
            audit_logger.log_entry(
                complaint_id=complaint_id,
                action=AuditAction.PROCESSING_COMPLETED,
                actor=ActorType.SYSTEM,
                actor_id="complaint-processor",
                details={
                    "processing_time_seconds": processing_time,
                    "final_severity": severity_result.get("severity"),
                    "assigned_department": escalation_result.get("assigned_department"),
                    "municipal_integration": municipal_result is not None
                },
                reasoning="End-to-end complaint processing completed successfully"
            )
            
            return final_result
            
        except Exception as e:
            logger.error(f"Error in end-to-end processing: {e}")
            
            # Log processing failure
            audit_logger.log_entry(
                complaint_id=complaint_data.get("complaint_id", "unknown"),
                action=AuditAction.PROCESSING_FAILED,
                actor=ActorType.SYSTEM,
                actor_id="complaint-processor",
                details={"error": str(e)},
                reasoning=f"End-to-end processing failed: {str(e)}"
            )
            
            return {
                "success": False,
                "error": str(e),
                "complaint_id": complaint_data.get("complaint_id")
            }
    
    async def _call_service(self, service_name: str, endpoint: str, data: Dict) -> Dict:
        """Make a call to a microservice."""
        try:
            service_url = self.service_registry.get_service_url(service_name)
            
            async with httpx.AsyncClient(timeout=self.processing_timeout) as client:
                response = await client.post(f"{service_url}{endpoint}", json=data)
                response.raise_for_status()
                return response.json()
                
        except Exception as e:
            logger.error(f"Service call failed - {service_name}{endpoint}: {e}")
            raise Exception(f"Service {service_name} call failed: {str(e)}")


class SystemMonitor:
    """Monitors overall system health and performance."""
    
    def __init__(self):
        self.service_registry = ServiceRegistry()
        self.alert_thresholds = {
            "response_time_ms": 5000,  # 5 seconds
            "error_rate_percent": 5.0,  # 5%
            "unhealthy_services": 2  # Max 2 unhealthy services
        }
    
    async def get_system_status(self) -> Dict:
        """Get comprehensive system status."""
        try:
            logger.info("Getting comprehensive system status")
            
            # Check service health
            service_health = await self.service_registry.check_all_services_health()
            
            # Check database health
            database_status = await self._check_database_status()
            
            # Check Redis health
            redis_status = await self._check_redis_status()
            
            # Get processing metrics
            processing_metrics = await self._get_processing_metrics()
            
            # Determine overall system status
            overall_status = self._determine_overall_status(
                service_health, database_status, redis_status, processing_metrics
            )
            
            return {
                "timestamp": datetime.utcnow().isoformat(),
                "overall_status": overall_status,
                "services": service_health,
                "database": database_status,
                "redis": redis_status,
                "processing_metrics": processing_metrics,
                "alerts": self._generate_alerts(service_health, processing_metrics)
            }
            
        except Exception as e:
            logger.error(f"Error getting system status: {e}")
            return {
                "timestamp": datetime.utcnow().isoformat(),
                "overall_status": "error",
                "error": str(e)
            }
    
    async def _check_database_status(self) -> Dict:
        """Check database connectivity and performance."""
        try:
            from .database import check_database_health_async
            
            start_time = datetime.utcnow()
            is_healthy = await check_database_health_async()
            response_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            return {
                "status": "healthy" if is_healthy else "unhealthy",
                "response_time_ms": response_time
            }
            
        except Exception as e:
            return {"status": "error", "error": str(e)}
    
    async def _check_redis_status(self) -> Dict:
        """Check Redis connectivity and performance."""
        try:
            start_time = datetime.utcnow()
            is_healthy = await redis_client.ping_async()
            response_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            return {
                "status": "healthy" if is_healthy else "unhealthy",
                "response_time_ms": response_time
            }
            
        except Exception as e:
            return {"status": "error", "error": str(e)}
    
    async def _get_processing_metrics(self) -> Dict:
        """Get processing performance metrics."""
        try:
            # Get metrics from Redis (simplified implementation)
            metrics_key = "system_metrics"
            metrics_data = await redis_client.get_async(metrics_key)
            
            if metrics_data:
                return json.loads(metrics_data)
            else:
                return {
                    "complaints_processed_today": 0,
                    "average_processing_time_ms": 0,
                    "error_rate_percent": 0.0,
                    "queue_length": 0
                }
                
        except Exception as e:
            logger.error(f"Error getting processing metrics: {e}")
            return {"error": str(e)}
    
    def _determine_overall_status(
        self, 
        service_health: Dict, 
        database_status: Dict, 
        redis_status: Dict, 
        processing_metrics: Dict
    ) -> str:
        """Determine overall system status."""
        # Check critical components
        if database_status.get("status") != "healthy":
            return "critical"
        
        if redis_status.get("status") != "healthy":
            return "degraded"
        
        # Check service health
        unhealthy_count = service_health.get("unhealthy_count", 0)
        if unhealthy_count >= self.alert_thresholds["unhealthy_services"]:
            return "degraded"
        
        # Check processing metrics
        error_rate = processing_metrics.get("error_rate_percent", 0)
        if error_rate >= self.alert_thresholds["error_rate_percent"]:
            return "degraded"
        
        return "healthy"
    
    def _generate_alerts(self, service_health: Dict, processing_metrics: Dict) -> List[Dict]:
        """Generate system alerts based on current status."""
        alerts = []
        
        # Service health alerts
        unhealthy_count = service_health.get("unhealthy_count", 0)
        if unhealthy_count > 0:
            alerts.append({
                "type": "service_health",
                "severity": "high" if unhealthy_count >= 3 else "medium",
                "message": f"{unhealthy_count} services are unhealthy",
                "details": service_health.get("unhealthy_services", [])
            })
        
        # Performance alerts
        error_rate = processing_metrics.get("error_rate_percent", 0)
        if error_rate >= self.alert_thresholds["error_rate_percent"]:
            alerts.append({
                "type": "performance",
                "severity": "high",
                "message": f"Error rate is {error_rate}% (threshold: {self.alert_thresholds['error_rate_percent']}%)",
                "details": {"current_error_rate": error_rate}
            })
        
        return alerts


# Global instances
service_registry = ServiceRegistry()
complaint_processor = ComplaintProcessor()
system_monitor = SystemMonitor()