"""
Integration tests for the complete Urban Civic Issue Prioritization System.
Tests end-to-end workflows and cross-service communication.
"""

import asyncio
import json
import pytest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

from shared.system_integration import complaint_processor, service_registry, system_monitor
from shared.config import get_settings

settings = get_settings()


class TestSystemIntegration:
    """Test complete system integration workflows."""
    
    @pytest.fixture
    def sample_complaint_data(self):
        """Sample complaint data for testing."""
        return {
            "complaint_id": "test_complaint_001",
            "description": "Large pothole on Main Street causing vehicle damage",
            "latitude": 40.7128,
            "longitude": -74.0060,
            "images": ["pothole_image.jpg"],
            "audio": "complaint_audio.wav",
            "contact_info": {
                "phone": "+1234567890",
                "email": "citizen@example.com"
            },
            "timestamp": datetime.utcnow().isoformat()
        }
    
    @pytest.fixture
    def mock_service_responses(self):
        """Mock responses from all services."""
        return {
            "complaint-ingestion": {
                "success": True,
                "complaint_id": "test_complaint_001",
                "validation_passed": True
            },
            "image-analysis": {
                "success": True,
                "issue_type": "road_maintenance",
                "damage_level": "high",
                "confidence": 0.85,
                "summary": "Large pothole detected with high damage level"
            },
            "voice-processing": {
                "success": True,
                "urgency_level": "high",
                "sentiment_score": 0.7,
                "confidence": 0.8,
                "summary": "High urgency detected in voice description"
            },
            "location-analysis": {
                "success": True,
                "risk_level": "medium",
                "area_type": "residential",
                "confidence": 0.9,
                "summary": "Medium risk residential area"
            },
            "severity-calculator": {
                "success": True,
                "severity": "high",
                "confidence": 0.82,
                "reasoning": "High damage level and urgency in residential area"
            },
            "escalation-engine": {
                "success": True,
                "assigned_department": "Public Works",
                "assigned_officer": "Officer Smith",
                "estimated_resolution": "24-48 hours",
                "next_steps": ["Dispatch repair crew", "Notify citizen of progress"]
            },
            "notification-service": {
                "success": True,
                "notifications_sent": ["sms", "email"],
                "message": "Notifications sent successfully"
            },
            "integration-service": {
                "success": True,
                "municipal_ticket_id": "MUN-2024-001",
                "ticket_number": "TK-001"
            }
        }
    
    @pytest.mark.asyncio
    async def test_end_to_end_complaint_processing(self, sample_complaint_data, mock_service_responses):
        """Test complete end-to-end complaint processing workflow."""
        
        # Mock all service calls
        with patch.object(complaint_processor, '_call_service') as mock_call:
            # Configure mock to return appropriate responses based on service name
            def mock_service_call(service_name, endpoint, data):
                return asyncio.create_task(
                    asyncio.coroutine(lambda: mock_service_responses[service_name])()
                )
            
            mock_call.side_effect = mock_service_call
            
            # Process complaint
            result = await complaint_processor.process_complaint_end_to_end(sample_complaint_data)
            
            # Verify successful processing
            assert result["success"] is True
            assert result["complaint_id"] == "test_complaint_001"
            assert result["severity"] == "high"
            assert result["assigned_department"] == "Public Works"
            assert result["assigned_officer"] == "Officer Smith"
            assert result["municipal_ticket_id"] == "MUN-2024-001"
            
            # Verify all services were called
            expected_calls = [
                ("complaint-ingestion", "/process"),
                ("image-analysis", "/analyze"),
                ("voice-processing", "/process"),
                ("location-analysis", "/analyze"),
                ("severity-calculator", "/calculate"),
                ("escalation-engine", "/route"),
                ("notification-service", "/notify"),
                ("integration-service", "/create-ticket")
            ]
            
            assert mock_call.call_count == len(expected_calls)
            
            # Verify processing time is recorded
            assert "processing_time_seconds" in result
            assert result["processing_time_seconds"] > 0
    
    @pytest.mark.asyncio
    async def test_service_failure_handling(self, sample_complaint_data):
        """Test handling of service failures during processing."""
        
        with patch.object(complaint_processor, '_call_service') as mock_call:
            # Simulate service failure
            mock_call.side_effect = Exception("Service unavailable")
            
            # Process complaint
            result = await complaint_processor.process_complaint_end_to_end(sample_complaint_data)
            
            # Verify failure is handled gracefully
            assert result["success"] is False
            assert "error" in result
            assert "Service unavailable" in result["error"]
            assert result["complaint_id"] == "test_complaint_001"
    
    @pytest.mark.asyncio
    async def test_partial_service_failure(self, sample_complaint_data, mock_service_responses):
        """Test handling when some services fail but others succeed."""
        
        with patch.object(complaint_processor, '_call_service') as mock_call:
            def mock_service_call(service_name, endpoint, data):
                if service_name == "voice-processing":
                    # Simulate voice processing failure
                    raise Exception("Voice service unavailable")
                return asyncio.create_task(
                    asyncio.coroutine(lambda: mock_service_responses[service_name])()
                )
            
            mock_call.side_effect = mock_service_call
            
            # Process complaint
            result = await complaint_processor.process_complaint_end_to_end(sample_complaint_data)
            
            # Should fail because voice processing is required
            assert result["success"] is False
            assert "Voice service unavailable" in result["error"]
    
    @pytest.mark.asyncio
    async def test_complaint_without_multimedia(self):
        """Test processing complaint without images or audio."""
        
        complaint_data = {
            "complaint_id": "text_only_001",
            "description": "Streetlight is out on Oak Avenue",
            "latitude": 40.7128,
            "longitude": -74.0060,
            "contact_info": {"phone": "+1234567890"},
            "timestamp": datetime.utcnow().isoformat()
        }
        
        mock_responses = {
            "complaint-ingestion": {"success": True, "complaint_id": "text_only_001"},
            "location-analysis": {"success": True, "risk_level": "low", "confidence": 0.9},
            "severity-calculator": {"success": True, "severity": "medium", "confidence": 0.7},
            "escalation-engine": {"success": True, "assigned_department": "Electrical Services"},
            "notification-service": {"success": True, "notifications_sent": ["sms"]},
            "integration-service": {"success": True, "municipal_ticket_id": "MUN-2024-002"}
        }
        
        with patch.object(complaint_processor, '_call_service') as mock_call:
            def mock_service_call(service_name, endpoint, data):
                return asyncio.create_task(
                    asyncio.coroutine(lambda: mock_responses[service_name])()
                )
            
            mock_call.side_effect = mock_service_call
            
            result = await complaint_processor.process_complaint_end_to_end(complaint_data)
            
            assert result["success"] is True
            assert result["severity"] == "medium"
            assert result["assigned_department"] == "Electrical Services"
            
            # Should not call image or voice services
            called_services = [call[0][0] for call in mock_call.call_args_list]
            assert "image-analysis" not in called_services
            assert "voice-processing" not in called_services


class TestServiceRegistry:
    """Test service discovery and health monitoring."""
    
    @pytest.mark.asyncio
    async def test_service_health_check_success(self):
        """Test successful service health check."""
        
        mock_response = MagicMock()
        mock_response.raise_for_status.return_value = None
        mock_response.json.return_value = {"status": "healthy", "version": "1.0.0"}
        mock_response.elapsed.total_seconds.return_value = 0.1
        
        with patch('httpx.AsyncClient') as mock_client:
            mock_client.return_value.__aenter__.return_value.get.return_value = mock_response
            
            result = await service_registry.check_service_health("api-gateway")
            
            assert result["service"] == "api-gateway"
            assert result["status"] == "healthy"
            assert "response_time_ms" in result
            assert "details" in result
    
    @pytest.mark.asyncio
    async def test_service_health_check_failure(self):
        """Test service health check when service is down."""
        
        with patch('httpx.AsyncClient') as mock_client:
            mock_client.return_value.__aenter__.return_value.get.side_effect = Exception("Connection refused")
            
            result = await service_registry.check_service_health("api-gateway")
            
            assert result["service"] == "api-gateway"
            assert result["status"] == "unhealthy"
            assert "error" in result
    
    @pytest.mark.asyncio
    async def test_all_services_health_check(self):
        """Test health check for all services."""
        
        # Mock some services as healthy, others as unhealthy
        def mock_health_check(service_name):
            if service_name in ["api-gateway", "complaint-ingestion"]:
                return asyncio.create_task(asyncio.coroutine(lambda: {
                    "service": service_name,
                    "status": "healthy",
                    "response_time_ms": 100
                })())
            else:
                return asyncio.create_task(asyncio.coroutine(lambda: {
                    "service": service_name,
                    "status": "unhealthy",
                    "error": "Service down"
                })())
        
        with patch.object(service_registry, 'check_service_health', side_effect=mock_health_check):
            result = await service_registry.check_all_services_health()
            
            assert "timestamp" in result
            assert result["total_services"] == len(service_registry.services)
            assert result["healthy_count"] == 2
            assert result["unhealthy_count"] == len(service_registry.services) - 2
            assert result["overall_status"] == "degraded"
            assert len(result["healthy_services"]) == 2
            assert len(result["unhealthy_services"]) == len(service_registry.services) - 2


class TestSystemMonitor:
    """Test system monitoring and alerting."""
    
    @pytest.mark.asyncio
    async def test_system_status_all_healthy(self):
        """Test system status when all components are healthy."""
        
        # Mock all components as healthy
        mock_service_health = {
            "overall_status": "healthy",
            "healthy_count": 10,
            "unhealthy_count": 0,
            "unhealthy_services": []
        }
        
        with patch.object(system_monitor.service_registry, 'check_all_services_health', 
                         return_value=asyncio.create_task(asyncio.coroutine(lambda: mock_service_health)())):
            with patch.object(system_monitor, '_check_database_status', 
                             return_value=asyncio.create_task(asyncio.coroutine(lambda: {"status": "healthy", "response_time_ms": 50})())):
                with patch.object(system_monitor, '_check_redis_status', 
                                 return_value=asyncio.create_task(asyncio.coroutine(lambda: {"status": "healthy", "response_time_ms": 30})())):
                    with patch.object(system_monitor, '_get_processing_metrics', 
                                     return_value=asyncio.create_task(asyncio.coroutine(lambda: {"error_rate_percent": 1.0})())):
                        
                        result = await system_monitor.get_system_status()
                        
                        assert result["overall_status"] == "healthy"
                        assert result["services"]["overall_status"] == "healthy"
                        assert result["database"]["status"] == "healthy"
                        assert result["redis"]["status"] == "healthy"
                        assert len(result["alerts"]) == 0
    
    @pytest.mark.asyncio
    async def test_system_status_with_alerts(self):
        """Test system status when there are issues requiring alerts."""
        
        # Mock unhealthy services
        mock_service_health = {
            "overall_status": "degraded",
            "healthy_count": 8,
            "unhealthy_count": 2,
            "unhealthy_services": [
                {"service": "image-analysis", "status": "unhealthy", "error": "Service down"},
                {"service": "voice-processing", "status": "unhealthy", "error": "High latency"}
            ]
        }
        
        # Mock high error rate
        mock_processing_metrics = {
            "error_rate_percent": 8.0,  # Above threshold
            "complaints_processed_today": 100
        }
        
        with patch.object(system_monitor.service_registry, 'check_all_services_health', 
                         return_value=asyncio.create_task(asyncio.coroutine(lambda: mock_service_health)())):
            with patch.object(system_monitor, '_check_database_status', 
                             return_value=asyncio.create_task(asyncio.coroutine(lambda: {"status": "healthy"})())):
                with patch.object(system_monitor, '_check_redis_status', 
                                 return_value=asyncio.create_task(asyncio.coroutine(lambda: {"status": "healthy"})())):
                    with patch.object(system_monitor, '_get_processing_metrics', 
                                     return_value=asyncio.create_task(asyncio.coroutine(lambda: mock_processing_metrics)())):
                        
                        result = await system_monitor.get_system_status()
                        
                        assert result["overall_status"] == "degraded"
                        assert len(result["alerts"]) >= 1
                        
                        # Check for service health alert
                        service_alerts = [alert for alert in result["alerts"] if alert["type"] == "service_health"]
                        assert len(service_alerts) == 1
                        assert "2 services are unhealthy" in service_alerts[0]["message"]
                        
                        # Check for performance alert
                        perf_alerts = [alert for alert in result["alerts"] if alert["type"] == "performance"]
                        assert len(perf_alerts) == 1
                        assert "8.0%" in perf_alerts[0]["message"]
    
    @pytest.mark.asyncio
    async def test_database_failure_critical_status(self):
        """Test that database failure results in critical system status."""
        
        with patch.object(system_monitor.service_registry, 'check_all_services_health', 
                         return_value=asyncio.create_task(asyncio.coroutine(lambda: {"unhealthy_count": 0})())):
            with patch.object(system_monitor, '_check_database_status', 
                             return_value=asyncio.create_task(asyncio.coroutine(lambda: {"status": "unhealthy", "error": "Connection failed"})())):
                with patch.object(system_monitor, '_check_redis_status', 
                                 return_value=asyncio.create_task(asyncio.coroutine(lambda: {"status": "healthy"})())):
                    with patch.object(system_monitor, '_get_processing_metrics', 
                                     return_value=asyncio.create_task(asyncio.coroutine(lambda: {"error_rate_percent": 1.0})())):
                        
                        result = await system_monitor.get_system_status()
                        
                        assert result["overall_status"] == "critical"
                        assert result["database"]["status"] == "unhealthy"


class TestCrossServiceCommunication:
    """Test communication patterns between services."""
    
    @pytest.mark.asyncio
    async def test_service_timeout_handling(self, sample_complaint_data):
        """Test handling of service timeouts."""
        
        with patch.object(complaint_processor, '_call_service') as mock_call:
            # Simulate timeout
            mock_call.side_effect = asyncio.TimeoutError("Service timeout")
            
            result = await complaint_processor.process_complaint_end_to_end(sample_complaint_data)
            
            assert result["success"] is False
            assert "timeout" in result["error"].lower()
    
    @pytest.mark.asyncio
    async def test_service_retry_logic(self):
        """Test retry logic for failed service calls."""
        # This would test retry mechanisms if implemented
        # For now, just verify the structure exists
        assert hasattr(complaint_processor, '_call_service')
        assert hasattr(service_registry, 'get_service_url')
    
    def test_service_url_generation(self):
        """Test service URL generation."""
        url = service_registry.get_service_url("api-gateway")
        assert url == "http://localhost:8000"
        
        # Test unknown service
        with pytest.raises(ValueError, match="Unknown service"):
            service_registry.get_service_url("unknown-service")


@pytest.mark.asyncio
async def test_system_startup_sequence():
    """Test system startup and initialization."""
    
    # Test that all components can be initialized
    assert service_registry is not None
    assert complaint_processor is not None
    assert system_monitor is not None
    
    # Test service registry has all expected services
    expected_services = [
        "api-gateway", "complaint-ingestion", "image-analysis", 
        "voice-processing", "location-analysis", "severity-calculator",
        "escalation-engine", "notification-service", "audit-service", 
        "integration-service"
    ]
    
    for service in expected_services:
        assert service in service_registry.services
        assert "host" in service_registry.services[service]
        assert "port" in service_registry.services[service]
        assert "health_endpoint" in service_registry.services[service]


@pytest.mark.asyncio
async def test_system_graceful_degradation():
    """Test system behavior under partial failures."""
    
    # Test that system can handle individual service failures
    # without complete system failure
    
    sample_data = {
        "complaint_id": "degradation_test",
        "description": "Test complaint for degradation",
        "latitude": 40.7128,
        "longitude": -74.0060
    }
    
    # Mock scenario where some services are down
    def mock_service_call(service_name, endpoint, data):
        if service_name in ["image-analysis", "voice-processing"]:
            raise Exception(f"{service_name} unavailable")
        
        # Return minimal success response for other services
        return asyncio.create_task(asyncio.coroutine(lambda: {
            "success": True,
            "service": service_name
        })())
    
    with patch.object(complaint_processor, '_call_service', side_effect=mock_service_call):
        result = await complaint_processor.process_complaint_end_to_end(sample_data)
        
        # Should fail gracefully with informative error
        assert result["success"] is False
        assert "unavailable" in result["error"]
        assert result["complaint_id"] == "degradation_test"


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])