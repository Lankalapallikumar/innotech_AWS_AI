"""
Logging configuration for the Urban Civic Issue Prioritization System.
"""

import logging
import sys
from typing import Any, Dict

import structlog
from structlog.stdlib import LoggerFactory

from .config import get_settings

settings = get_settings()


def configure_logging():
    """Configure structured logging for the application."""
    
    # Configure structlog
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer() if settings.monitoring.log_format == "json"
            else structlog.dev.ConsoleRenderer(),
        ],
        context_class=dict,
        logger_factory=LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )
    
    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, settings.monitoring.log_level.upper()),
    )


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """Get a configured logger instance."""
    return structlog.get_logger(name)


class RequestLogger:
    """Request logging middleware helper."""
    
    def __init__(self, service_name: str):
        self.service_name = service_name
        self.logger = get_logger(f"{service_name}.requests")
    
    def log_request(
        self,
        method: str,
        path: str,
        status_code: int,
        duration_ms: float,
        user_id: str = None,
        **kwargs: Any,
    ):
        """Log HTTP request details."""
        self.logger.info(
            "HTTP request processed",
            service=self.service_name,
            method=method,
            path=path,
            status_code=status_code,
            duration_ms=duration_ms,
            user_id=user_id,
            **kwargs,
        )
    
    def log_error(
        self,
        method: str,
        path: str,
        error: Exception,
        user_id: str = None,
        **kwargs: Any,
    ):
        """Log HTTP request error."""
        self.logger.error(
            "HTTP request error",
            service=self.service_name,
            method=method,
            path=path,
            error=str(error),
            error_type=type(error).__name__,
            user_id=user_id,
            **kwargs,
        )


class AuditLogger:
    """Audit logging for security and compliance."""
    
    def __init__(self, service_name: str):
        self.service_name = service_name
        self.logger = get_logger(f"{service_name}.audit")
    
    def log_action(
        self,
        action: str,
        actor_id: str,
        actor_type: str,
        resource_id: str = None,
        resource_type: str = None,
        details: Dict[str, Any] = None,
        **kwargs: Any,
    ):
        """Log audit action."""
        self.logger.info(
            "Audit action",
            service=self.service_name,
            action=action,
            actor_id=actor_id,
            actor_type=actor_type,
            resource_id=resource_id,
            resource_type=resource_type,
            details=details or {},
            **kwargs,
        )
    
    def log_security_event(
        self,
        event_type: str,
        severity: str,
        description: str,
        actor_id: str = None,
        ip_address: str = None,
        **kwargs: Any,
    ):
        """Log security event."""
        self.logger.warning(
            "Security event",
            service=self.service_name,
            event_type=event_type,
            severity=severity,
            description=description,
            actor_id=actor_id,
            ip_address=ip_address,
            **kwargs,
        )


# Initialize logging configuration
configure_logging()