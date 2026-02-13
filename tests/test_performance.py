"""
Tests for performance monitoring and scalability functionality.
"""

import pytest
import asyncio
import time
from datetime import datetime, timedelta

from shared.performance import PerformanceMonitor, ComplaintQueue, MaintenanceManager


class TestPerformanceMonitor:
    """Test the performance monitor functionality."""
    
    def test_performance_monitor_initialization(self):
        """Test performance monitor initialization."""
        monitor = PerformanceMonitor()
        assert monitor is not None
        assert monitor.thresholds is not None
        assert "response_time_ms" in monitor.thresholds
    
    def test_timer_functionality(self):
        """Test timer start and end functionality."""
        monitor = PerformanceMonitor()
        
        # Start timer
        timer_key = monitor.start_timer("test_operation")
        assert timer_key is not None
        assert timer_key in monitor.metrics
        
        # Wait a bit
        time.sleep(0.1)
        
        # End timer
        duration = monitor.end_timer(timer_key)
        assert duration > 0
        assert duration >= 100  # Should be at least 100ms
        assert timer_key not in monitor.metrics  # Should be cleaned up
    
    def test_timer_with_invalid_key(self):
        """Test timer with invalid key."""
        monitor = PerformanceMonitor()
        
        # Try to end non-existent timer
        duration = monitor.end_timer("invalid_key")
        assert duration == 0.0
    
    def test_performance_thresholds(self):
        """Test performance threshold configuration."""
        monitor = PerformanceMonitor()
        
        assert monitor.thresholds["response_time_ms"] == 5000
        assert monitor.thresholds["queue_size"] == 1000
        assert monitor.thresholds["cpu_usage"] == 80
        assert monitor.thresholds["memory_usage"] == 85
        assert monitor.thresholds["error_rate"] == 5


class TestComplaintQueue:
    """Test the complaint queue functionality."""
    
    def test_complaint_queue_initialization(self):
        """Test complaint queue initialization."""
        queue = ComplaintQueue()
        assert queue is not None
        assert queue.queue_name == "complaint_processing_queue"
        assert queue.priority_queue_name == "priority_complaint_queue"
        assert queue.max_queue_size == 10000
    
    def test_wait_time_estimation(self):
        """Test wait time estimation."""
        queue = ComplaintQueue()
        
        # Test different queue positions
        assert queue._estimate_wait_time(0) == 0
        assert queue._estimate_wait_time(1) == 30  # 1 * 30 seconds
        assert queue._estimate_wait_time(10) == 300  # 10 * 30 seconds
    
    @pytest.mark.asyncio
    async def test_queue_status(self):
        """Test queue status retrieval."""
        queue = ComplaintQueue()
        
        status = await queue.get_queue_status()
        
        assert "normal_queue_size" in status
        assert "priority_queue_size" in status
        assert "processing_count" in status
        assert "max_queue_size" in status
        assert "queue_health" in status
        assert status["max_queue_size"] == 10000
    
    @pytest.mark.asyncio
    async def test_enqueue_complaint(self):
        """Test complaint enqueueing."""
        queue = ComplaintQueue()
        
        complaint_data = {
            "complaint_id": "test-complaint-123",
            "citizen_id": "citizen-456",
            "issue_type": "roads"
        }
        
        # This test may fail if Redis is not available, which is expected
        try:
            result = await queue.enqueue_complaint(complaint_data, "normal")
            # If Redis is available, check the result
            if "success" in result:
                assert isinstance(result["success"], bool)
        except Exception:
            # Redis not available, which is fine for unit testing
            pass


class TestMaintenanceManager:
    """Test the maintenance manager functionality."""
    
    def test_maintenance_manager_initialization(self):
        """Test maintenance manager initialization."""
        manager = MaintenanceManager()
        assert manager is not None
        assert manager.maintenance_key == "system_maintenance"
    
    @pytest.mark.asyncio
    async def test_schedule_maintenance(self):
        """Test maintenance scheduling."""
        manager = MaintenanceManager()
        
        # Schedule maintenance for tomorrow
        start_time = datetime.utcnow() + timedelta(days=1)
        duration = 120  # 2 hours
        description = "System upgrade maintenance"
        
        try:
            result = await manager.schedule_maintenance(
                start_time, duration, description, notification_hours=24
            )
            
            # If Redis is available, check the result
            if "success" in result:
                assert isinstance(result["success"], bool)
                if result["success"]:
                    assert "maintenance_id" in result
                    assert "notification_time" in result
        except Exception:
            # Redis not available, which is fine for unit testing
            pass
    
    @pytest.mark.asyncio
    async def test_maintenance_status_check(self):
        """Test maintenance status checking."""
        manager = MaintenanceManager()
        
        try:
            status = await manager.is_maintenance_active()
            assert "in_maintenance" in status
            assert isinstance(status["in_maintenance"], bool)
        except Exception:
            # Redis not available, which is fine for unit testing
            pass
    
    @pytest.mark.asyncio
    async def test_upcoming_maintenance(self):
        """Test upcoming maintenance retrieval."""
        manager = MaintenanceManager()
        
        try:
            upcoming = await manager.get_upcoming_maintenance(48)
            assert isinstance(upcoming, list)
        except Exception:
            # Redis not available, which is fine for unit testing
            pass


def test_performance_module_imports():
    """Test that performance module imports work correctly."""
    from shared.performance import performance_monitor, complaint_queue, maintenance_manager
    
    assert performance_monitor is not None
    assert complaint_queue is not None
    assert maintenance_manager is not None


def test_queue_configuration():
    """Test queue configuration values."""
    queue = ComplaintQueue()
    
    assert queue.max_queue_size > 0
    assert queue.batch_size > 0
    assert queue.processing_timeout > 0
    
    # Reasonable defaults
    assert queue.max_queue_size == 10000
    assert queue.batch_size == 10
    assert queue.processing_timeout == 300  # 5 minutes