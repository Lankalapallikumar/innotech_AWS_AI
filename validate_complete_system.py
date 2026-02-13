#!/usr/bin/env python3
"""
Complete system validation for the Urban Civic Issue Prioritization System.
Validates all components, configurations, and integrations.
"""

import asyncio
import json
import logging
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from shared.config import get_settings
from shared.database import check_database_health_async
from shared.redis_client import get_redis_client
from shared.system_integration import service_registry, system_monitor

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

settings = get_settings()
redis_client = get_redis_client()


class SystemValidator:
    """Comprehensive system validation."""
    
    def __init__(self):
        self.validation_results = {
            "timestamp": datetime.utcnow().isoformat(),
            "overall_status": "unknown",
            "validations": {},
            "errors": [],
            "warnings": [],
            "summary": {}
        }
    
    async def run_complete_validation(self) -> Dict:
        """Run complete system validation."""
        logger.info("Starting complete system validation...")
        
        try:
            # Core infrastructure validation
            await self._validate_infrastructure()
            
            # Service validation
            await self._validate_services()
            
            # Configuration validation
            self._validate_configuration()
            
            # File structure validation
            self._validate_file_structure()
            
            # Integration validation
            await self._validate_integrations()
            
            # Security validation
            self._validate_security_configuration()
            
            # Performance validation
            await self._validate_performance_requirements()
            
            # Generate final assessment
            self._generate_final_assessment()
            
            logger.info("System validation completed")
            return self.validation_results
            
        except Exception as e:
            logger.error(f"Validation failed with error: {e}")
            self.validation_results["overall_status"] = "failed"
            self.validation_results["errors"].append(f"Validation process failed: {str(e)}")
            return self.validation_results
    
    async def _validate_infrastructure(self):
        """Validate core infrastructure components."""
        logger.info("Validating infrastructure...")
        
        infrastructure_results = {
            "database": {"status": "unknown", "details": {}},
            "redis": {"status": "unknown", "details": {}},
            "file_system": {"status": "unknown", "details": {}}
        }
        
        # Database validation
        try:
            db_healthy = await check_database_health_async()
            infrastructure_results["database"] = {
                "status": "healthy" if db_healthy else "unhealthy",
                "details": {"connection": "successful" if db_healthy else "failed"}
            }
        except Exception as e:
            infrastructure_results["database"] = {
                "status": "error",
                "details": {"error": str(e)}
            }
            self.validation_results["errors"].append(f"Database validation failed: {e}")
        
        # Redis validation
        try:
            redis_healthy = await redis_client.ping_async()
            infrastructure_results["redis"] = {
                "status": "healthy" if redis_healthy else "unhealthy",
                "details": {"connection": "successful" if redis_healthy else "failed"}
            }
        except Exception as e:
            infrastructure_results["redis"] = {
                "status": "error",
                "details": {"error": str(e)}
            }
            self.validation_results["errors"].append(f"Redis validation failed: {e}")
        
        # File system validation
        try:
            required_dirs = ["uploads", "temp", "models"]
            missing_dirs = []
            
            for dir_name in required_dirs:
                if not os.path.exists(dir_name):
                    missing_dirs.append(dir_name)
            
            infrastructure_results["file_system"] = {
                "status": "healthy" if not missing_dirs else "warning",
                "details": {
                    "missing_directories": missing_dirs,
                    "required_directories": required_dirs
                }
            }
            
            if missing_dirs:
                self.validation_results["warnings"].append(f"Missing directories: {missing_dirs}")
                
        except Exception as e:
            infrastructure_results["file_system"] = {
                "status": "error",
                "details": {"error": str(e)}
            }
        
        self.validation_results["validations"]["infrastructure"] = infrastructure_results
    
    async def _validate_services(self):
        """Validate all microservices."""
        logger.info("Validating services...")
        
        try:
            service_health = await service_registry.check_all_services_health()
            
            self.validation_results["validations"]["services"] = {
                "overall_status": service_health.get("overall_status", "unknown"),
                "total_services": service_health.get("total_services", 0),
                "healthy_count": service_health.get("healthy_count", 0),
                "unhealthy_count": service_health.get("unhealthy_count", 0),
                "healthy_services": service_health.get("healthy_services", []),
                "unhealthy_services": service_health.get("unhealthy_services", [])
            }
            
            # Add warnings for unhealthy services
            for unhealthy in service_health.get("unhealthy_services", []):
                self.validation_results["warnings"].append(
                    f"Service {unhealthy.get('service')} is unhealthy: {unhealthy.get('error', 'Unknown error')}"
                )
                
        except Exception as e:
            self.validation_results["errors"].append(f"Service validation failed: {e}")
            self.validation_results["validations"]["services"] = {"status": "error", "error": str(e)}
    
    def _validate_configuration(self):
        """Validate system configuration."""
        logger.info("Validating configuration...")
        
        config_results = {
            "environment": settings.environment,
            "debug_mode": settings.debug,
            "service_version": settings.service_version,
            "database_configured": bool(settings.database.url),
            "redis_configured": bool(settings.redis.url),
            "ai_settings": {
                "confidence_threshold": settings.ai.confidence_threshold,
                "google_cloud_configured": bool(settings.ai.google_cloud_project)
            },
            "security_settings": {
                "jwt_configured": bool(settings.security.jwt_secret_key),
                "password_policy": {
                    "min_length": settings.security.password_min_length,
                    "max_attempts": settings.security.max_login_attempts
                }
            },
            "integration_settings": {
                "municipal_integration_enabled": settings.integration.enable_municipal_integration,
                "municipal_api_configured": bool(settings.integration.municipal_api_base_url)
            }
        }
        
        # Check for production readiness
        if settings.environment == "production":
            if settings.debug:
                self.validation_results["warnings"].append("Debug mode is enabled in production")
            
            if settings.security.jwt_secret_key == "your-super-secret-jwt-key-change-this-in-production":
                self.validation_results["errors"].append("Default JWT secret key is being used in production")
        
        self.validation_results["validations"]["configuration"] = config_results
    
    def _validate_file_structure(self):
        """Validate project file structure."""
        logger.info("Validating file structure...")
        
        required_files = [
            "pyproject.toml",
            "README.md",
            "docker-compose.yml",
            "shared/__init__.py",
            "shared/config.py",
            "shared/database.py",
            "shared/redis_client.py",
            "shared/models/__init__.py",
            "shared/models/base.py",
            "shared/models/complaint.py",
            "shared/models/audit.py",
            "shared/audit.py",
            "shared/security.py",
            "shared/validation.py",
            "shared/severity.py",
            "shared/escalation.py",
            "shared/geospatial.py",
            "shared/integration.py",
            "shared/explainable_ai.py",
            "shared/feedback_learning.py",
            "shared/abuse_prevention.py",
            "shared/system_integration.py"
        ]
        
        required_service_files = []
        services = [
            "api-gateway", "complaint-ingestion", "image-analysis", "voice-processing",
            "location-analysis", "severity-calculator", "escalation-engine",
            "notification-service", "audit-service", "integration-service"
        ]
        
        for service in services:
            required_service_files.extend([
                f"services/{service}/main.py",
                f"services/{service}/Dockerfile"
            ])
        
        all_required_files = required_files + required_service_files
        
        missing_files = []
        existing_files = []
        
        for file_path in all_required_files:
            if os.path.exists(file_path):
                existing_files.append(file_path)
            else:
                missing_files.append(file_path)
        
        file_structure_results = {
            "total_required_files": len(all_required_files),
            "existing_files_count": len(existing_files),
            "missing_files_count": len(missing_files),
            "missing_files": missing_files,
            "completion_percentage": (len(existing_files) / len(all_required_files)) * 100
        }
        
        if missing_files:
            self.validation_results["warnings"].append(f"Missing {len(missing_files)} required files")
        
        self.validation_results["validations"]["file_structure"] = file_structure_results
    
    async def _validate_integrations(self):
        """Validate external integrations."""
        logger.info("Validating integrations...")
        
        integration_results = {
            "municipal_api": {"status": "not_configured", "details": {}},
            "google_cloud": {"status": "not_configured", "details": {}},
            "email_service": {"status": "not_configured", "details": {}}
        }
        
        # Municipal API integration
        if settings.integration.enable_municipal_integration:
            if settings.integration.municipal_api_base_url:
                integration_results["municipal_api"] = {
                    "status": "configured",
                    "details": {
                        "base_url": settings.integration.municipal_api_base_url,
                        "api_key_configured": bool(settings.integration.municipal_api_key)
                    }
                }
            else:
                integration_results["municipal_api"] = {
                    "status": "misconfigured",
                    "details": {"error": "Integration enabled but no API URL configured"}
                }
                self.validation_results["warnings"].append("Municipal integration enabled but not properly configured")
        
        # Google Cloud integration
        if settings.ai.google_cloud_project:
            integration_results["google_cloud"] = {
                "status": "configured",
                "details": {
                    "project_id": settings.ai.google_cloud_project,
                    "credentials_configured": bool(settings.ai.google_application_credentials)
                }
            }
        
        # Email service
        if settings.email.smtp_host:
            integration_results["email_service"] = {
                "status": "configured",
                "details": {
                    "smtp_host": settings.email.smtp_host,
                    "smtp_port": settings.email.smtp_port,
                    "tls_enabled": settings.email.smtp_use_tls
                }
            }
        
        self.validation_results["validations"]["integrations"] = integration_results
    
    def _validate_security_configuration(self):
        """Validate security configuration."""
        logger.info("Validating security configuration...")
        
        security_results = {
            "jwt_configuration": {
                "secret_key_set": bool(settings.security.jwt_secret_key),
                "algorithm": settings.security.jwt_algorithm,
                "expiration_hours": settings.security.jwt_expiration_hours,
                "using_default_key": settings.security.jwt_secret_key in [
                    "your-super-secret-jwt-key-change-this-in-production",
                    "ucips-production-jwt-secret-key-2024-change-this-in-production"
                ]
            },
            "password_policy": {
                "min_length": settings.security.password_min_length,
                "max_attempts": settings.security.max_login_attempts,
                "lockout_duration": settings.security.lockout_duration_minutes
            },
            "rate_limiting": {
                "enabled": settings.rate_limit.enable_rate_limiting,
                "requests_per_minute": settings.rate_limit.requests_per_minute,
                "requests_per_hour": settings.rate_limit.requests_per_hour
            },
            "file_upload_security": {
                "max_file_size": settings.upload.max_file_size,
                "allowed_image_types": settings.upload.allowed_image_types,
                "allowed_audio_types": settings.upload.allowed_audio_types
            }
        }
        
        # Security warnings
        if security_results["jwt_configuration"]["using_default_key"]:
            self.validation_results["errors"].append("Default JWT secret key is being used - security risk!")
        
        if settings.security.password_min_length < 8:
            self.validation_results["warnings"].append("Password minimum length is less than 8 characters")
        
        if not settings.rate_limit.enable_rate_limiting:
            self.validation_results["warnings"].append("Rate limiting is disabled - potential security risk")
        
        self.validation_results["validations"]["security"] = security_results
    
    async def _validate_performance_requirements(self):
        """Validate performance-related configurations."""
        logger.info("Validating performance requirements...")
        
        performance_results = {
            "database_pool": {
                "pool_size": settings.database.pool_size,
                "max_overflow": settings.database.max_overflow,
                "pool_timeout": settings.database.pool_timeout
            },
            "redis_connections": {
                "max_connections": settings.redis.max_connections,
                "socket_timeout": settings.redis.socket_timeout
            },
            "ai_settings": {
                "confidence_threshold": settings.ai.confidence_threshold,
                "gpu_enabled": settings.ai.enable_gpu
            },
            "monitoring": {
                "metrics_enabled": settings.monitoring.enable_metrics,
                "log_level": settings.monitoring.log_level,
                "tracing_enabled": settings.monitoring.enable_tracing
            }
        }
        
        # Performance recommendations
        if settings.database.pool_size < 10:
            self.validation_results["warnings"].append("Database pool size is quite small for production use")
        
        if settings.ai.confidence_threshold < 0.5:
            self.validation_results["warnings"].append("AI confidence threshold is very low - may affect decision quality")
        
        self.validation_results["validations"]["performance"] = performance_results
    
    def _generate_final_assessment(self):
        """Generate final system assessment."""
        logger.info("Generating final assessment...")
        
        # Count validation results
        total_validations = len(self.validation_results["validations"])
        error_count = len(self.validation_results["errors"])
        warning_count = len(self.validation_results["warnings"])
        
        # Determine overall status
        if error_count > 0:
            overall_status = "failed"
        elif warning_count > 5:
            overall_status = "warning"
        else:
            overall_status = "passed"
        
        # Calculate completion metrics
        file_structure = self.validation_results["validations"].get("file_structure", {})
        completion_percentage = file_structure.get("completion_percentage", 0)
        
        services = self.validation_results["validations"].get("services", {})
        healthy_services = services.get("healthy_count", 0)
        total_services = services.get("total_services", 0)
        service_health_percentage = (healthy_services / total_services * 100) if total_services > 0 else 0
        
        self.validation_results["overall_status"] = overall_status
        self.validation_results["summary"] = {
            "total_validations": total_validations,
            "error_count": error_count,
            "warning_count": warning_count,
            "file_completion_percentage": completion_percentage,
            "service_health_percentage": service_health_percentage,
            "ready_for_deployment": overall_status == "passed" and completion_percentage >= 95,
            "recommendations": self._generate_recommendations()
        }
    
    def _generate_recommendations(self) -> List[str]:
        """Generate recommendations based on validation results."""
        recommendations = []
        
        # Security recommendations
        if any("JWT secret key" in error for error in self.validation_results["errors"]):
            recommendations.append("Change the default JWT secret key before deployment")
        
        # Performance recommendations
        if self.validation_results["validations"].get("performance", {}).get("database_pool", {}).get("pool_size", 0) < 10:
            recommendations.append("Consider increasing database pool size for production")
        
        # Service recommendations
        services = self.validation_results["validations"].get("services", {})
        if services.get("unhealthy_count", 0) > 0:
            recommendations.append("Fix unhealthy services before deployment")
        
        # Integration recommendations
        integrations = self.validation_results["validations"].get("integrations", {})
        if integrations.get("municipal_api", {}).get("status") == "not_configured":
            recommendations.append("Configure municipal API integration for full functionality")
        
        # File structure recommendations
        file_structure = self.validation_results["validations"].get("file_structure", {})
        if file_structure.get("completion_percentage", 0) < 100:
            recommendations.append("Complete missing files for full system functionality")
        
        return recommendations


async def main():
    """Main validation function."""
    print("=" * 80)
    print("URBAN CIVIC ISSUE PRIORITIZATION SYSTEM - COMPLETE VALIDATION")
    print("=" * 80)
    print()
    
    validator = SystemValidator()
    results = await validator.run_complete_validation()
    
    # Print results
    print(f"Validation completed at: {results['timestamp']}")
    print(f"Overall Status: {results['overall_status'].upper()}")
    print()
    
    # Print summary
    summary = results.get("summary", {})
    print("SUMMARY:")
    print(f"  Total Validations: {summary.get('total_validations', 0)}")
    print(f"  Errors: {summary.get('error_count', 0)}")
    print(f"  Warnings: {summary.get('warning_count', 0)}")
    print(f"  File Completion: {summary.get('file_completion_percentage', 0):.1f}%")
    print(f"  Service Health: {summary.get('service_health_percentage', 0):.1f}%")
    print(f"  Ready for Deployment: {'YES' if summary.get('ready_for_deployment') else 'NO'}")
    print()
    
    # Print errors
    if results["errors"]:
        print("ERRORS:")
        for error in results["errors"]:
            print(f"  ❌ {error}")
        print()
    
    # Print warnings
    if results["warnings"]:
        print("WARNINGS:")
        for warning in results["warnings"]:
            print(f"  ⚠️  {warning}")
        print()
    
    # Print recommendations
    recommendations = summary.get("recommendations", [])
    if recommendations:
        print("RECOMMENDATIONS:")
        for rec in recommendations:
            print(f"  💡 {rec}")
        print()
    
    # Print detailed results
    print("DETAILED VALIDATION RESULTS:")
    for category, details in results["validations"].items():
        print(f"  {category.upper()}:")
        if isinstance(details, dict):
            for key, value in details.items():
                if isinstance(value, (str, int, float, bool)):
                    print(f"    {key}: {value}")
                elif isinstance(value, list) and len(value) <= 5:
                    print(f"    {key}: {value}")
                elif isinstance(value, dict) and len(value) <= 3:
                    print(f"    {key}: {value}")
        print()
    
    # Save results to file
    results_file = "validation_results.json"
    with open(results_file, "w") as f:
        json.dump(results, f, indent=2, default=str)
    
    print(f"Detailed results saved to: {results_file}")
    print()
    
    # Final status
    if results["overall_status"] == "passed":
        print("🎉 SYSTEM VALIDATION PASSED! The Urban Civic Issue Prioritization System is ready.")
    elif results["overall_status"] == "warning":
        print("⚠️  SYSTEM VALIDATION PASSED WITH WARNINGS. Review warnings before deployment.")
    else:
        print("❌ SYSTEM VALIDATION FAILED. Fix errors before proceeding.")
    
    print("=" * 80)
    
    return results["overall_status"] == "passed"


if __name__ == "__main__":
    try:
        success = asyncio.run(main())
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\nValidation interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\nValidation failed with error: {e}")
        sys.exit(1)