"""
Configuration management for the Urban Civic Issue Prioritization System.
"""

import os
from typing import List, Optional

from pydantic import Field, validator
from pydantic_settings import BaseSettings


class DatabaseSettings(BaseSettings):
    """Database configuration settings."""

    url: str = Field(
        default="postgresql://ucips_user:ucips_password@localhost:5432/ucips_db",
        description="Database connection URL",
    )
    echo: bool = Field(default=False, description="Enable SQL query logging")
    pool_size: int = Field(default=10, description="Connection pool size")
    max_overflow: int = Field(default=20, description="Maximum pool overflow")
    pool_timeout: int = Field(default=30, description="Pool timeout in seconds")

    class Config:
        env_prefix = "DATABASE_"


class RedisSettings(BaseSettings):
    """Redis configuration settings."""

    url: str = Field(
        default="redis://localhost:6379", description="Redis connection URL"
    )
    max_connections: int = Field(default=20, description="Maximum connections")
    socket_timeout: int = Field(default=30, description="Socket timeout in seconds")
    socket_connect_timeout: int = Field(
        default=30, description="Socket connect timeout in seconds"
    )
    retry_on_timeout: bool = Field(
        default=True, description="Retry on timeout errors"
    )

    class Config:
        env_prefix = "REDIS_"


class SecuritySettings(BaseSettings):
    """Security configuration settings."""

    jwt_secret_key: str = Field(
        default="your-super-secret-jwt-key-change-this-in-production",
        description="JWT secret key",
    )
    jwt_algorithm: str = Field(default="HS256", description="JWT algorithm")
    jwt_expiration_hours: int = Field(
        default=24, description="JWT expiration time in hours"
    )
    password_min_length: int = Field(
        default=8, description="Minimum password length"
    )
    max_login_attempts: int = Field(
        default=5, description="Maximum login attempts before lockout"
    )
    lockout_duration_minutes: int = Field(
        default=30, description="Account lockout duration in minutes"
    )

    class Config:
        env_prefix = "SECURITY_"


class FileUploadSettings(BaseSettings):
    """File upload configuration settings."""

    max_file_size: int = Field(default=10485760, description="Maximum file size (10MB)")
    max_files_per_complaint: int = Field(
        default=5, description="Maximum files per complaint"
    )
    allowed_image_types: List[str] = Field(
        default=["image/jpeg", "image/png", "image/webp"],
        description="Allowed image MIME types",
    )
    allowed_audio_types: List[str] = Field(
        default=["audio/wav", "audio/mp3", "audio/m4a"],
        description="Allowed audio MIME types",
    )
    upload_path: str = Field(default="./uploads", description="Upload directory path")
    temp_path: str = Field(default="./temp", description="Temporary files path")

    @validator("allowed_image_types", "allowed_audio_types", pre=True)
    def parse_mime_types(cls, v):
        """Parse comma-separated MIME types from environment variables."""
        if isinstance(v, str):
            return [mime.strip() for mime in v.split(",")]
        return v

    class Config:
        env_prefix = "UPLOAD_"


class AISettings(BaseSettings):
    """AI and ML configuration settings."""

    confidence_threshold: float = Field(
        default=0.7, description="Minimum confidence threshold for AI decisions"
    )
    model_update_interval_hours: int = Field(
        default=24, description="Model update check interval in hours"
    )
    google_cloud_project: Optional[str] = Field(
        default=None, description="Google Cloud project ID"
    )
    google_application_credentials: Optional[str] = Field(
        default=None, description="Path to Google Cloud credentials file"
    )
    model_path: str = Field(default="./models", description="Local model storage path")
    enable_gpu: bool = Field(default=False, description="Enable GPU acceleration")

    class Config:
        env_prefix = "AI_"


class RateLimitSettings(BaseSettings):
    """Rate limiting configuration settings."""

    requests_per_minute: int = Field(
        default=60, description="Requests per minute per IP"
    )
    requests_per_hour: int = Field(default=1000, description="Requests per hour per IP")
    burst_size: int = Field(default=10, description="Burst request size")
    enable_rate_limiting: bool = Field(
        default=True, description="Enable rate limiting"
    )

    class Config:
        env_prefix = "RATE_LIMIT_"


class MonitoringSettings(BaseSettings):
    """Monitoring and observability settings."""

    enable_metrics: bool = Field(default=True, description="Enable Prometheus metrics")
    metrics_port: int = Field(default=9000, description="Metrics server port")
    log_level: str = Field(default="INFO", description="Logging level")
    log_format: str = Field(default="json", description="Log format (json or text)")
    enable_tracing: bool = Field(default=False, description="Enable distributed tracing")
    jaeger_endpoint: Optional[str] = Field(
        default=None, description="Jaeger tracing endpoint"
    )

    @validator("log_level")
    def validate_log_level(cls, v):
        """Validate log level."""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if v.upper() not in valid_levels:
            raise ValueError(f"Log level must be one of: {valid_levels}")
        return v.upper()

    @validator("log_format")
    def validate_log_format(cls, v):
        """Validate log format."""
        valid_formats = ["json", "text"]
        if v.lower() not in valid_formats:
            raise ValueError(f"Log format must be one of: {valid_formats}")
        return v.lower()

    class Config:
        env_prefix = "MONITORING_"


class EmailSettings(BaseSettings):
    """Email notification settings."""

    smtp_host: Optional[str] = Field(default=None, description="SMTP server host")
    smtp_port: int = Field(default=587, description="SMTP server port")
    smtp_username: Optional[str] = Field(default=None, description="SMTP username")
    smtp_password: Optional[str] = Field(default=None, description="SMTP password")
    smtp_use_tls: bool = Field(default=True, description="Use TLS for SMTP")
    from_email: str = Field(
        default="noreply@ucips.gov", description="Default from email address"
    )
    from_name: str = Field(
        default="Urban Civic Issue Prioritization System", description="From name"
    )

    class Config:
        env_prefix = "EMAIL_"


class IntegrationSettings(BaseSettings):
    """External system integration settings."""

    municipal_api_base_url: Optional[str] = Field(
        default=None, description="Municipal system API base URL"
    )
    municipal_api_key: Optional[str] = Field(
        default=None, description="Municipal system API key"
    )
    municipal_api_timeout: int = Field(
        default=30, description="Municipal API timeout in seconds"
    )
    enable_municipal_integration: bool = Field(
        default=False, description="Enable municipal system integration"
    )

    class Config:
        env_prefix = "INTEGRATION_"


class Settings(BaseSettings):
    """Main application settings."""

    # Service identification
    service_name: str = Field(default="ucips", description="Service name")
    service_version: str = Field(default="0.1.0", description="Service version")
    environment: str = Field(default="development", description="Environment name")
    debug: bool = Field(default=False, description="Enable debug mode")

    # Server configuration
    host: str = Field(default="0.0.0.0", description="Server host")
    port: int = Field(default=8000, description="Server port")
    workers: int = Field(default=1, description="Number of worker processes")

    # Component settings
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    redis: RedisSettings = Field(default_factory=RedisSettings)
    security: SecuritySettings = Field(default_factory=SecuritySettings)
    upload: FileUploadSettings = Field(default_factory=FileUploadSettings)
    ai: AISettings = Field(default_factory=AISettings)
    rate_limit: RateLimitSettings = Field(default_factory=RateLimitSettings)
    monitoring: MonitoringSettings = Field(default_factory=MonitoringSettings)
    email: EmailSettings = Field(default_factory=EmailSettings)
    integration: IntegrationSettings = Field(default_factory=IntegrationSettings)

    @validator("environment")
    def validate_environment(cls, v):
        """Validate environment name."""
        valid_envs = ["development", "testing", "staging", "production"]
        if v.lower() not in valid_envs:
            raise ValueError(f"Environment must be one of: {valid_envs}")
        return v.lower()

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get application settings."""
    return settings