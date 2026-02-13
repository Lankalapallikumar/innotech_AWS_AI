"""
Simple infrastructure setup validation tests.
"""

import os
import pytest


class TestInfrastructureSetup:
    """Test infrastructure components are properly configured."""
    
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
            "shared/models/__init__.py",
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
    
    def test_service_main_files_have_fastapi_app(self):
        """Test that service main files contain FastAPI app definitions."""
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
            main_file = f"services/{service}/main.py"
            with open(main_file, "r") as f:
                content = f.read()
            
            assert "FastAPI" in content, f"FastAPI not found in {main_file}"
            assert "app = FastAPI" in content, f"FastAPI app not defined in {main_file}"
            assert "/health" in content, f"Health endpoint not found in {main_file}"
    
    def test_dockerfiles_have_required_structure(self):
        """Test that Dockerfiles have required structure."""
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
            dockerfile = f"services/{service}/Dockerfile"
            with open(dockerfile, "r") as f:
                content = f.read()
            
            assert "FROM python:3.11-slim" in content, f"Python base image not found in {dockerfile}"
            assert "COPY requirements.txt" in content, f"Requirements copy not found in {dockerfile}"
            assert "COPY shared/" in content, f"Shared modules copy not found in {dockerfile}"
            assert "HEALTHCHECK" in content, f"Health check not found in {dockerfile}"


if __name__ == "__main__":
    pytest.main([__file__])