"""
Metrics collection for the Urban Civic Issue Prioritization System.
"""

import time
from functools import wraps
from typing import Callable, Dict, Optional

from prometheus_client import Counter, Histogram, Info, start_http_server

from .config import get_settings

settings = get_settings()

# Define metrics
REQUEST_COUNT = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['service', 'method', 'endpoint', 'status_code']
)

REQUEST_DURATION = Histogram(
    'http_request_duration_seconds',
    'HTTP request duration in seconds',
    ['service', 'method', 'endpoint']
)

COMPLAINT_PROCESSING_DURATION = Histogram(
    'complaint_processing_duration_seconds',
    'Time taken to process complaints',
    ['service', 'stage']
)

AI_MODEL_INFERENCE_DURATION = Histogram(
    'ai_model_inference_duration_seconds',
    'Time taken for AI model inference',
    ['service', 'model_type']
)

DATABASE_OPERATIONS = Counter(
    'database_operations_total',
    'Total database operations',
    ['service', 'operation', 'table']
)

CACHE_OPERATIONS = Counter(
    'cache_operations_total',
    'Total cache operations',
    ['service', 'operation', 'hit_miss']
)

ERROR_COUNT = Counter(
    'errors_total',
    'Total errors',
    ['service', 'error_type']
)

SERVICE_INFO = Info(
    'service_info',
    'Service information'
)


class MetricsCollector:
    """Metrics collection helper."""
    
    def __init__(self, service_name: str):
        self.service_name = service_name
        
        # Set service info
        SERVICE_INFO.info({
            'service': service_name,
            'version': settings.service_version,
            'environment': settings.environment,
        })
    
    def record_request(
        self,
        method: str,
        endpoint: str,
        status_code: int,
        duration: float,
    ):
        """Record HTTP request metrics."""
        REQUEST_COUNT.labels(
            service=self.service_name,
            method=method,
            endpoint=endpoint,
            status_code=status_code,
        ).inc()
        
        REQUEST_DURATION.labels(
            service=self.service_name,
            method=method,
            endpoint=endpoint,
        ).observe(duration)
    
    def record_complaint_processing(
        self,
        stage: str,
        duration: float,
    ):
        """Record complaint processing metrics."""
        COMPLAINT_PROCESSING_DURATION.labels(
            service=self.service_name,
            stage=stage,
        ).observe(duration)
    
    def record_ai_inference(
        self,
        model_type: str,
        duration: float,
    ):
        """Record AI model inference metrics."""
        AI_MODEL_INFERENCE_DURATION.labels(
            service=self.service_name,
            model_type=model_type,
        ).observe(duration)
    
    def record_database_operation(
        self,
        operation: str,
        table: str,
    ):
        """Record database operation metrics."""
        DATABASE_OPERATIONS.labels(
            service=self.service_name,
            operation=operation,
            table=table,
        ).inc()
    
    def record_cache_operation(
        self,
        operation: str,
        hit_miss: str,
    ):
        """Record cache operation metrics."""
        CACHE_OPERATIONS.labels(
            service=self.service_name,
            operation=operation,
            hit_miss=hit_miss,
        ).inc()
    
    def record_error(
        self,
        error_type: str,
    ):
        """Record error metrics."""
        ERROR_COUNT.labels(
            service=self.service_name,
            error_type=error_type,
        ).inc()


def timed_operation(metric_name: str, labels: Optional[Dict[str, str]] = None):
    """Decorator to time operations and record metrics."""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = await func(*args, **kwargs)
                return result
            finally:
                duration = time.time() - start_time
                # Record metric based on metric_name
                # This is a simplified implementation
                pass
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                return result
            finally:
                duration = time.time() - start_time
                # Record metric based on metric_name
                # This is a simplified implementation
                pass
        
        # Return appropriate wrapper based on function type
        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


def start_metrics_server(port: int = None):
    """Start Prometheus metrics server."""
    if not settings.monitoring.enable_metrics:
        return
    
    port = port or settings.monitoring.metrics_port
    start_http_server(port)


# Global metrics collector instances will be created by each service
_metrics_collectors: Dict[str, MetricsCollector] = {}


def get_metrics_collector(service_name: str) -> MetricsCollector:
    """Get or create metrics collector for a service."""
    if service_name not in _metrics_collectors:
        _metrics_collectors[service_name] = MetricsCollector(service_name)
    return _metrics_collectors[service_name]