"""
Tests for infrastructure setup validation.
"""

import os
import pytest
from unittest.mock import patch, MagicMock

from shared.config import get_settings
from shared.database import DatabaseManager
from shared.redis_client import RedisClient


class TestInfrastructureSetup:
    """Test infrastructure components are properly configured."""

    def test_settings_configuration(self):
        """Test that settings are properly configured."""
        settings = get_settings()
        
        assert settings.service_name == "ucips"
        assert settings.service_version == "0.1.0"
        assert settings.database.url is not None
        assert settings.redis.url is not None
        
    def test_database_manager_initialization(self):
        """Test database manager can be initialized."""
        db_manager = DatabaseManager()
        
        assert db_manager.sync_engine is not None
        assert db_manager.async_engine is not None
        
    def test_redis_client_initialization(self):
        """Test Redis client can be initialized."""
        redis_client = RedisClient()
        
        # Test sync client creation
        with patch('redis.Redis.from_url') as mock_redis:
            mock_redis.return_value = MagicMock()
            client = redis_client.get_sync_client()
            assert client is not None
            mock_redis.assert_called_once()
    
    def test_service_directories_exist(self):
        """Test that all service directories are created."""
        services = [
            "api-gateway",
            "complaint-ingestion", 
            "image-analysis",
            "voice-processing",
            "location-analysis",
            "severity-calculator",
            "escalation-engine",
            "notification-service",
            "audit-service",
            "integration-service",
        ]
        
        for service in services:
            service_dir = f"services/{service}"
            assert os.path.exists(service_dir), f"Service directory {service_dir} does not exist"
            assert os.path.exists(f"{service_dir}/main.py"), f"Main file for {service} does not exist"
            assert os.path.exists(f"{service_dir}/Dockerfile"), f"Dockerfile for {service} does not exist"
    
    def test_shared_modules_exist(self):
        """Test that shared modules are created."""
        shared_files = [
            "shared/__init__.py",
            "shared/config.py",
            "shared/database.py", 
            "shared/redis_client.py",
            "shared/logging.py",
            "shared/metrics.py",
            "shared/models/base.py",
            "shared/models/complaint.py",
            "shared/models/municipality.py",
            "shared/models/analysis.py",
            "shared/models/audit.py",
        ]
        
        for file_path in shared_files:
            assert os.path.exists(file_path), f"Shared file {file_path} does not exist"
    
    def test_configuration_files_exist(self):
        """Test that configuration files are created."""
        config_files = [
            "docker-compose.yml",
            "requirements.txt",
            ".env.example",
            "pyproject.toml",
            "README.md",
            "database/init/01-init.sql",
            "monitoring/prometheus.yml",
            "monitoring/grafana/datasources/prometheus.yml",
            "monitoring/grafana/dashboards/dashboard.yml",
        ]
        
        for file_path in config_files:
            assert os.path.exists(file_path), f"Configuration file {file_path} does not exist"
    
    def test_docker_compose_structure(self):
        """Test Docker Compose file has required services."""
        with open("docker-compose.yml", "r") as f:
            content = f.read()
        
        required_services = [
            "postgres",
            "redis", 
            "api-gateway",
            "complaint-ingestion",
            "image-analysis",
            "voice-processing",
            "location-analysis",
            "severity-calculator",
            "escalation-engine",
            "notification-service",
            "audit-service",
            "integration-service",
            "prometheus",
            "grafana",
        ]
        
        for service in required_services:
            assert service in content, f"Service {service} not found in docker-compose.yml"
    
    def test_requirements_file_has_dependencies(self):
        """Test requirements.txt has necessary dependencies."""
        with open("requirements.txt", "r") as f:
            content = f.read()
        
        required_deps = [
            "fastapi",
            "uvicorn",
            "sqlalchemy",
            "asyncpg",
            "redis",
            "pydantic",
            "prometheus-client",
        ]
        
        for dep in required_deps:
            assert dep in content, f"Dependency {dep} not found in requirements.txt"


if __name__ == "__main__":
    pytest.main([__file__])