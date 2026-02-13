#!/usr/bin/env python3
"""
Validation script for Urban Civic Issue Prioritization System infrastructure setup.
"""

import os
import sys
from pathlib import Path


def check_file_exists(file_path: str, description: str) -> bool:
    """Check if a file exists and report the result."""
    exists = os.path.exists(file_path)
    status = "✓" if exists else "✗"
    print(f"{status} {description}: {file_path}")
    return exists


def check_directory_structure():
    """Check the overall directory structure."""
    print("=== Directory Structure ===")
    
    # Check services
    services = [
        "api-gateway", "complaint-ingestion", "image-analysis", "voice-processing",
        "location-analysis", "severity-calculator", "escalation-engine", 
        "notification-service", "audit-service", "integration-service"
    ]
    
    all_services_exist = True
    for service in services:
        service_dir = f"services/{service}"
        main_file = f"{service_dir}/main.py"
        dockerfile = f"{service_dir}/Dockerfile"
        
        dir_exists = check_file_exists(service_dir, f"Service directory")
        main_exists = check_file_exists(main_file, f"  Main file")
        docker_exists = check_file_exists(dockerfile, f"  Dockerfile")
        
        if not (dir_exists and main_exists and docker_exists):
            all_services_exist = False
    
    return all_services_exist


def check_shared_modules():
    """Check shared modules."""
    print("\n=== Shared Modules ===")
    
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
    
    all_shared_exist = True
    for file_path in shared_files:
        if not check_file_exists(file_path, "Shared module"):
            all_shared_exist = False
    
    return all_shared_exist


def check_configuration_files():
    """Check configuration files."""
    print("\n=== Configuration Files ===")
    
    config_files = [
        ("docker-compose.yml", "Docker Compose configuration"),
        ("requirements.txt", "Python dependencies"),
        (".env.example", "Environment configuration template"),
        ("pyproject.toml", "Python project configuration"),
        ("README.md", "Project documentation"),
        ("database/init/01-init.sql", "Database initialization script"),
        ("monitoring/prometheus.yml", "Prometheus configuration"),
        ("monitoring/grafana/datasources/prometheus.yml", "Grafana datasource"),
        ("monitoring/grafana/dashboards/dashboard.yml", "Grafana dashboard config"),
    ]
    
    all_config_exist = True
    for file_path, description in config_files:
        if not check_file_exists(file_path, description):
            all_config_exist = False
    
    return all_config_exist


def check_docker_compose_content():
    """Check Docker Compose file content."""
    print("\n=== Docker Compose Content ===")
    
    try:
        with open("docker-compose.yml", "r") as f:
            content = f.read()
        
        required_services = [
            "postgres", "redis", "api-gateway", "complaint-ingestion",
            "image-analysis", "voice-processing", "location-analysis",
            "severity-calculator", "escalation-engine", "notification-service",
            "audit-service", "integration-service", "prometheus", "grafana"
        ]
        
        all_services_found = True
        for service in required_services:
            if service in content:
                print(f"✓ Service defined: {service}")
            else:
                print(f"✗ Service missing: {service}")
                all_services_found = False
        
        return all_services_found
        
    except FileNotFoundError:
        print("✗ docker-compose.yml not found")
        return False


def check_requirements_content():
    """Check requirements.txt content."""
    print("\n=== Requirements Content ===")
    
    try:
        with open("requirements.txt", "r") as f:
            content = f.read()
        
        required_deps = [
            "fastapi", "uvicorn", "sqlalchemy", "asyncpg", "redis",
            "pydantic", "prometheus-client", "google-cloud-speech"
        ]
        
        all_deps_found = True
        for dep in required_deps:
            if dep in content:
                print(f"✓ Dependency found: {dep}")
            else:
                print(f"✗ Dependency missing: {dep}")
                all_deps_found = False
        
        return all_deps_found
        
    except FileNotFoundError:
        print("✗ requirements.txt not found")
        return False


def main():
    """Main validation function."""
    print("Urban Civic Issue Prioritization System - Infrastructure Validation")
    print("=" * 70)
    
    # Change to script directory
    script_dir = Path(__file__).parent
    os.chdir(script_dir)
    
    # Run all checks
    checks = [
        check_directory_structure(),
        check_shared_modules(),
        check_configuration_files(),
        check_docker_compose_content(),
        check_requirements_content(),
    ]
    
    # Summary
    print("\n" + "=" * 70)
    print("VALIDATION SUMMARY")
    print("=" * 70)
    
    passed_checks = sum(checks)
    total_checks = len(checks)
    
    if passed_checks == total_checks:
        print(f"✓ All {total_checks} validation checks passed!")
        print("\nInfrastructure setup is complete and ready for deployment.")
        print("\nNext steps:")
        print("1. Copy .env.example to .env and configure your environment")
        print("2. Run 'docker-compose up -d' to start all services")
        print("3. Check service health at http://localhost:8000/health")
        return 0
    else:
        print(f"✗ {total_checks - passed_checks} out of {total_checks} checks failed!")
        print("\nPlease fix the issues above before proceeding.")
        return 1


if __name__ == "__main__":
    sys.exit(main())