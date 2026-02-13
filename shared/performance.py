"""
Performance monitoring and scalability utilities.
"""

import asyncio
import logging
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from .database import get_sync_db
from .redis_client import get_redis_client

logger = logging.getLogger(__name__)


class PerformanceMonitor:
    """Monitors system performance and handles scalability."""
    
    def __init__(self):
        self.redis_client = get_redis_client()
        self.metrics = {}
        self.queue_stats = {}
        
        # Performance thresholds
        self.thresholds = {
            "response_time_ms": 5000,      # 5 seconds max response time
            "queue_size": 1000,            # Max queue size before scaling
            "cpu_usage": 80,               # Max CPU usage percentage
            "memory_usage": 85,            # Max memory usage percentage
            "error_rate": 5                # Max error rate percentage
        }
    
    def start_timer(self, operation_id: str) -> str:
        """Start timing an operation."""
        timer_key = f"timer:{operation_id}:{int(time.time() * 1000)}"
        self.metrics[timer_key] = {
            "start_time": time.time(),
            "operation": operation_id
        }
        return timer_key
    
    def end_timer(self, timer_key: str) -> float:
        """End timing an operation and return duration in milliseconds."""
        if timer_key not in self.metrics:
            return 0.0
        
        start_time = self.metrics[timer_key]["start_time"]
        duration_ms = (time.time() - start_time) * 1000
        
        operation = self.metrics[timer_key]["operation"]
        self._record_performance_metric(operation, duration_ms)
        
        # Clean up
        del self.metrics[timer_key]
        
        return duration_ms
    
    def _record_performance_metric(self, operation: str, duration_ms: float):
        """Record performance metric to Redis."""
        try:
            metric_key = f"performance:{operation}:{datetime.utcnow().strftime('%Y%m%d%H')}"
            
            # Store in Redis with expiration
            self.redis_client.lpush(metric_key, duration_ms)
            self.redis_client.expire(metric_key, 86400)  # Keep for 24 hours
            
            # Keep only last 100 measurements per hour
            self.redis_client.ltrim(metric_key, 0, 99)
            
        except Exception as e:
            logger.error(f"Error recording performance metric: {e}")
    
    def get_performance_stats(self, operation: str, hours: int = 1) -> Dict:
        """Get performance statistics for an operation."""
        try:
            stats = {
                "operation": operation,
                "measurements": 0,
                "avg_duration_ms": 0,
                "min_duration_ms": 0,
                "max_duration_ms": 0,
                "p95_duration_ms": 0
            }
            
            all_durations = []
            
            # Collect data from last N hours
            for hour_offset in range(hours):
                target_hour = datetime.utcnow() - timedelta(hours=hour_offset)
                metric_key = f"performance:{operation}:{target_hour.strftime('%Y%m%d%H')}"
                
                durations = self.redis_client.lrange(metric_key, 0, -1)
                all_durations.extend([float(d) for d in durations])
            
            if all_durations:
                all_durations.sort()
                stats["measurements"] = len(all_durations)
                stats["avg_duration_ms"] = sum(all_durations) / len(all_durations)
                stats["min_duration_ms"] = min(all_durations)
                stats["max_duration_ms"] = max(all_durations)
                
                # Calculate 95th percentile
                p95_index = int(len(all_durations) * 0.95)
                stats["p95_duration_ms"] = all_durations[p95_index] if p95_index < len(all_durations) else all_durations[-1]
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting performance stats: {e}")
            return {"operation": operation, "error": str(e)}


class ComplaintQueue:
    """Manages complaint processing queue for high load scenarios."""
    
    def __init__(self):
        self.redis_client = get_redis_client()
        self.queue_name = "complaint_processing_queue"
        self.priority_queue_name = "priority_complaint_queue"
        self.processing_queue_name = "processing_complaints"
        
        # Queue configuration
        self.max_queue_size = 10000
        self.batch_size = 10
        self.processing_timeout = 300  # 5 minutes
    
    async def enqueue_complaint(self, complaint_data: Dict, priority: str = "normal") -> Dict:
        """Add complaint to processing queue."""
        try:
            queue_item = {
                "complaint_id": complaint_data["complaint_id"],
                "data": complaint_data,
                "enqueued_at": datetime.utcnow().isoformat(),
                "priority": priority,
                "attempts": 0
            }
            
            # Choose queue based on priority
            queue_name = self.priority_queue_name if priority == "high" else self.queue_name
            
            # Check queue size
            current_size = await self._get_queue_size(queue_name)
            if current_size >= self.max_queue_size:
                return {
                    "success": False,
                    "error": "Queue is full",
                    "queue_size": current_size,
                    "estimated_wait_time": self._estimate_wait_time(current_size)
                }
            
            # Add to queue
            await self.redis_client.lpush_async(queue_name, str(queue_item))
            
            # Update queue stats
            await self._update_queue_stats(queue_name, "enqueued")
            
            return {
                "success": True,
                "queue_position": current_size + 1,
                "estimated_wait_time": self._estimate_wait_time(current_size + 1)
            }
            
        except Exception as e:
            logger.error(f"Error enqueuing complaint: {e}")
            return {"success": False, "error": str(e)}
    
    async def dequeue_complaint(self, worker_id: str) -> Optional[Dict]:
        """Get next complaint from queue for processing."""
        try:
            # Try priority queue first
            item = await self.redis_client.brpoplpush_async(
                self.priority_queue_name, 
                self.processing_queue_name, 
                timeout=1
            )
            
            # If no priority items, try normal queue
            if not item:
                item = await self.redis_client.brpoplpush_async(
                    self.queue_name, 
                    self.processing_queue_name, 
                    timeout=1
                )
            
            if item:
                complaint_data = eval(item)  # In production, use proper JSON parsing
                complaint_data["worker_id"] = worker_id
                complaint_data["processing_started_at"] = datetime.utcnow().isoformat()
                
                # Set processing timeout
                await self.redis_client.expire_async(
                    f"processing:{complaint_data['complaint_id']}", 
                    self.processing_timeout
                )
                
                await self._update_queue_stats("processing", "dequeued")
                return complaint_data
            
            return None
            
        except Exception as e:
            logger.error(f"Error dequeuing complaint: {e}")
            return None
    
    async def complete_processing(self, complaint_id: str, success: bool = True):
        """Mark complaint processing as complete."""
        try:
            # Remove from processing queue
            processing_items = await self.redis_client.lrange_async(self.processing_queue_name, 0, -1)
            
            for item in processing_items:
                complaint_data = eval(item)
                if complaint_data["complaint_id"] == complaint_id:
                    await self.redis_client.lrem_async(self.processing_queue_name, 1, item)
                    break
            
            # Update stats
            status = "completed" if success else "failed"
            await self._update_queue_stats("processing", status)
            
            # Clean up processing timeout
            await self.redis_client.delete_async(f"processing:{complaint_id}")
            
        except Exception as e:
            logger.error(f"Error completing processing for {complaint_id}: {e}")
    
    async def _get_queue_size(self, queue_name: str) -> int:
        """Get current queue size."""
        try:
            return await self.redis_client.llen_async(queue_name)
        except Exception:
            return 0
    
    def _estimate_wait_time(self, queue_position: int) -> int:
        """Estimate wait time in seconds based on queue position."""
        # Assume average processing time of 30 seconds per complaint
        avg_processing_time = 30
        return queue_position * avg_processing_time
    
    async def _update_queue_stats(self, queue_type: str, action: str):
        """Update queue statistics."""
        try:
            stats_key = f"queue_stats:{queue_type}:{datetime.utcnow().strftime('%Y%m%d%H')}"
            await self.redis_client.hincrby_async(stats_key, action, 1)
            await self.redis_client.expire_async(stats_key, 86400)  # Keep for 24 hours
        except Exception as e:
            logger.error(f"Error updating queue stats: {e}")
    
    async def get_queue_status(self) -> Dict:
        """Get current queue status and statistics."""
        try:
            status = {
                "normal_queue_size": await self._get_queue_size(self.queue_name),
                "priority_queue_size": await self._get_queue_size(self.priority_queue_name),
                "processing_count": await self._get_queue_size(self.processing_queue_name),
                "max_queue_size": self.max_queue_size,
                "estimated_processing_time": 30,  # seconds
                "queue_health": "healthy"
            }
            
            total_queued = status["normal_queue_size"] + status["priority_queue_size"]
            
            # Determine queue health
            if total_queued > self.max_queue_size * 0.9:
                status["queue_health"] = "critical"
            elif total_queued > self.max_queue_size * 0.7:
                status["queue_health"] = "warning"
            
            # Add estimated wait times
            status["normal_queue_wait_time"] = self._estimate_wait_time(status["normal_queue_size"])
            status["priority_queue_wait_time"] = self._estimate_wait_time(status["priority_queue_size"])
            
            return status
            
        except Exception as e:
            logger.error(f"Error getting queue status: {e}")
            return {"error": str(e)}


class MaintenanceManager:
    """Manages system maintenance notifications and scheduling."""
    
    def __init__(self):
        self.redis_client = get_redis_client()
        self.maintenance_key = "system_maintenance"
    
    async def schedule_maintenance(
        self, 
        start_time: datetime, 
        duration_minutes: int,
        description: str,
        notification_hours: int = 24
    ) -> Dict:
        """Schedule system maintenance with advance notification."""
        try:
            maintenance_data = {
                "start_time": start_time.isoformat(),
                "end_time": (start_time + timedelta(minutes=duration_minutes)).isoformat(),
                "duration_minutes": duration_minutes,
                "description": description,
                "scheduled_at": datetime.utcnow().isoformat(),
                "notification_sent": False,
                "status": "scheduled"
            }
            
            # Store maintenance schedule
            maintenance_id = f"maintenance_{int(start_time.timestamp())}"
            await self.redis_client.hset_async(
                self.maintenance_key, 
                maintenance_id, 
                str(maintenance_data)
            )
            
            # Schedule notification
            notification_time = start_time - timedelta(hours=notification_hours)
            if notification_time > datetime.utcnow():
                await self._schedule_notification(maintenance_id, notification_time, maintenance_data)
            
            return {
                "success": True,
                "maintenance_id": maintenance_id,
                "notification_time": notification_time.isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error scheduling maintenance: {e}")
            return {"success": False, "error": str(e)}
    
    async def _schedule_notification(self, maintenance_id: str, notification_time: datetime, maintenance_data: Dict):
        """Schedule maintenance notification."""
        try:
            # In a real system, this would integrate with a job scheduler
            # For now, we'll store the notification schedule
            notification_key = f"maintenance_notifications:{maintenance_id}"
            notification_data = {
                "maintenance_id": maintenance_id,
                "notification_time": notification_time.isoformat(),
                "maintenance_data": maintenance_data,
                "sent": False
            }
            
            await self.redis_client.set_async(
                notification_key, 
                str(notification_data),
                ex=86400 * 7  # Keep for 7 days
            )
            
        except Exception as e:
            logger.error(f"Error scheduling notification: {e}")
    
    async def get_upcoming_maintenance(self, hours_ahead: int = 48) -> List[Dict]:
        """Get upcoming maintenance within specified hours."""
        try:
            upcoming = []
            cutoff_time = datetime.utcnow() + timedelta(hours=hours_ahead)
            
            maintenance_items = await self.redis_client.hgetall_async(self.maintenance_key)
            
            for maintenance_id, data_str in maintenance_items.items():
                maintenance_data = eval(data_str)  # In production, use proper JSON parsing
                start_time = datetime.fromisoformat(maintenance_data["start_time"])
                
                if datetime.utcnow() <= start_time <= cutoff_time:
                    maintenance_data["maintenance_id"] = maintenance_id
                    upcoming.append(maintenance_data)
            
            # Sort by start time
            upcoming.sort(key=lambda x: x["start_time"])
            return upcoming
            
        except Exception as e:
            logger.error(f"Error getting upcoming maintenance: {e}")
            return []
    
    async def is_maintenance_active(self) -> Dict:
        """Check if system is currently in maintenance mode."""
        try:
            current_time = datetime.utcnow()
            maintenance_items = await self.redis_client.hgetall_async(self.maintenance_key)
            
            for maintenance_id, data_str in maintenance_items.items():
                maintenance_data = eval(data_str)
                start_time = datetime.fromisoformat(maintenance_data["start_time"])
                end_time = datetime.fromisoformat(maintenance_data["end_time"])
                
                if start_time <= current_time <= end_time:
                    return {
                        "in_maintenance": True,
                        "maintenance_id": maintenance_id,
                        "description": maintenance_data["description"],
                        "end_time": maintenance_data["end_time"]
                    }
            
            return {"in_maintenance": False}
            
        except Exception as e:
            logger.error(f"Error checking maintenance status: {e}")
            return {"in_maintenance": False, "error": str(e)}


# Global instances
performance_monitor = PerformanceMonitor()
complaint_queue = ComplaintQueue()
maintenance_manager = MaintenanceManager()