"""
Municipal system integration utilities.
"""

import json
import logging
from datetime import datetime
from typing import Dict, List, Optional
from urllib.parse import urljoin

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from .audit import audit_logger
from .config import get_settings
from .models.audit import ActorType, AuditAction

logger = logging.getLogger(__name__)
settings = get_settings()


class MunicipalIntegration:
    """Handles integration with municipal systems."""
    
    def __init__(self):
        self.base_url = settings.integration.municipal_api_base_url
        self.api_key = settings.integration.municipal_api_key
        self.timeout = 30
        
        # Integration configuration
        self.endpoints = {
            "tickets": "/api/v1/tickets",
            "departments": "/api/v1/departments",
            "officers": "/api/v1/officers",
            "status_update": "/api/v1/tickets/{ticket_id}/status",
            "sync": "/api/v1/sync"
        }
        
        # Retry configuration
        self.max_retries = 3
        self.retry_delay = 1  # seconds
    
    def _get_headers(self) -> Dict[str, str]:
        """Get HTTP headers for API requests."""
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "Urban-Civic-Issue-System/1.0"
        }
        
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        
        return headers
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10)
    )
    async def _make_request(
        self, 
        method: str, 
        endpoint: str, 
        data: Optional[Dict] = None,
        params: Optional[Dict] = None
    ) -> Dict:
        """Make HTTP request to municipal API with retry logic."""
        if not self.base_url:
            raise Exception("Municipal API base URL not configured")
        
        url = urljoin(self.base_url, endpoint)
        headers = self._get_headers()
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                if method.upper() == "GET":
                    response = await client.get(url, headers=headers, params=params)
                elif method.upper() == "POST":
                    response = await client.post(url, headers=headers, json=data)
                elif method.upper() == "PUT":
                    response = await client.put(url, headers=headers, json=data)
                elif method.upper() == "DELETE":
                    response = await client.delete(url, headers=headers)
                else:
                    raise ValueError(f"Unsupported HTTP method: {method}")
                
                response.raise_for_status()
                
                # Try to parse JSON response
                try:
                    return response.json()
                except json.JSONDecodeError:
                    return {"status": "success", "data": response.text}
                
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error {e.response.status_code} for {url}: {e.response.text}")
            raise Exception(f"Municipal API error: {e.response.status_code}")
        except httpx.RequestError as e:
            logger.error(f"Request error for {url}: {e}")
            raise Exception(f"Municipal API connection error: {str(e)}")
    
    async def create_ticket(self, complaint_data: Dict) -> Dict:
        """Create a ticket in the municipal system."""
        try:
            logger.info(f"Creating municipal ticket for complaint {complaint_data.get('complaint_id')}")
            
            # Transform complaint data to municipal ticket format
            ticket_data = self._transform_complaint_to_ticket(complaint_data)
            
            # Make API call
            response = await self._make_request("POST", self.endpoints["tickets"], ticket_data)
            
            # Log successful integration
            audit_logger.log_entry(
                complaint_id=complaint_data.get("complaint_id", "unknown"),
                action=AuditAction.INTEGRATION_CALLED,
                actor=ActorType.SYSTEM,
                actor_id="municipal-integration",
                details={
                    "operation": "create_ticket",
                    "municipal_ticket_id": response.get("ticket_id"),
                    "status": "success"
                },
                reasoning="Successfully created ticket in municipal system"
            )
            
            return {
                "success": True,
                "municipal_ticket_id": response.get("ticket_id"),
                "ticket_number": response.get("ticket_number"),
                "created_at": response.get("created_at")
            }
            
        except Exception as e:
            logger.error(f"Error creating municipal ticket: {e}")
            
            # Log failed integration
            audit_logger.log_entry(
                complaint_id=complaint_data.get("complaint_id", "unknown"),
                action=AuditAction.INTEGRATION_CALLED,
                actor=ActorType.SYSTEM,
                actor_id="municipal-integration",
                details={
                    "operation": "create_ticket",
                    "status": "failed",
                    "error": str(e)
                },
                reasoning=f"Failed to create municipal ticket: {str(e)}"
            )
            
            return {"success": False, "error": str(e)}
    
    def _transform_complaint_to_ticket(self, complaint_data: Dict) -> Dict:
        """Transform complaint data to municipal ticket format."""
        return {
            "external_id": complaint_data.get("complaint_id"),
            "title": f"Civic Issue: {complaint_data.get('issue_type', 'Unknown').title()}",
            "description": complaint_data.get("description", "Civic issue reported through AI system"),
            "category": complaint_data.get("issue_type", "general"),
            "priority": self._map_severity_to_priority(complaint_data.get("severity", "medium")),
            "location": {
                "latitude": complaint_data.get("latitude"),
                "longitude": complaint_data.get("longitude"),
                "address": complaint_data.get("address", "Location from GPS coordinates")
            },
            "reporter": {
                "type": "citizen",
                "contact_method": "system"
            },
            "source": "urban_civic_ai_system",
            "created_at": complaint_data.get("created_at", datetime.utcnow().isoformat()),
            "metadata": {
                "ai_confidence": complaint_data.get("ai_confidence"),
                "analysis_results": complaint_data.get("analysis_summary")
            }
        }
    
    def _map_severity_to_priority(self, severity: str) -> str:
        """Map AI severity levels to municipal priority levels."""
        severity_mapping = {
            "critical": "urgent",
            "high": "high",
            "medium": "normal",
            "low": "low"
        }
        return severity_mapping.get(severity.lower(), "normal")
    
    async def update_ticket_status(self, municipal_ticket_id: str, status: str, notes: str = "") -> Dict:
        """Update ticket status in municipal system."""
        try:
            logger.info(f"Updating municipal ticket {municipal_ticket_id} status to {status}")
            
            update_data = {
                "status": status,
                "notes": notes,
                "updated_at": datetime.utcnow().isoformat(),
                "updated_by": "urban_civic_ai_system"
            }
            
            endpoint = self.endpoints["status_update"].format(ticket_id=municipal_ticket_id)
            response = await self._make_request("PUT", endpoint, update_data)
            
            return {"success": True, "updated_at": response.get("updated_at")}
            
        except Exception as e:
            logger.error(f"Error updating municipal ticket status: {e}")
            return {"success": False, "error": str(e)}
    
    async def sync_complaint_data(self, complaint_data: Dict) -> Dict:
        """Sync complaint data with municipal database."""
        try:
            logger.info(f"Syncing complaint {complaint_data.get('complaint_id')} with municipal database")
            
            sync_data = {
                "complaint_id": complaint_data.get("complaint_id"),
                "status": complaint_data.get("status"),
                "assigned_department": complaint_data.get("assigned_department"),
                "assigned_officer": complaint_data.get("assigned_officer"),
                "resolution_notes": complaint_data.get("resolution_notes"),
                "last_updated": datetime.utcnow().isoformat()
            }
            
            response = await self._make_request("POST", self.endpoints["sync"], sync_data)
            
            return {"success": True, "sync_id": response.get("sync_id")}
            
        except Exception as e:
            logger.error(f"Error syncing complaint data: {e}")
            return {"success": False, "error": str(e)}
    
    async def get_departments(self) -> List[Dict]:
        """Get list of departments from municipal system."""
        try:
            logger.info("Fetching departments from municipal system")
            
            response = await self._make_request("GET", self.endpoints["departments"])
            
            return response.get("departments", [])
            
        except Exception as e:
            logger.error(f"Error fetching departments: {e}")
            return []
    
    async def get_officers(self, department_id: Optional[str] = None) -> List[Dict]:
        """Get list of officers from municipal system."""
        try:
            logger.info(f"Fetching officers from municipal system (department: {department_id})")
            
            params = {"department_id": department_id} if department_id else None
            response = await self._make_request("GET", self.endpoints["officers"], params=params)
            
            return response.get("officers", [])
            
        except Exception as e:
            logger.error(f"Error fetching officers: {e}")
            return []
    
    async def get_complaint_status(self, complaint_id: str) -> Dict:
        """Get complaint status from municipal system."""
        try:
            logger.info(f"Fetching status for complaint {complaint_id}")
            
            endpoint = f"/api/v1/complaints/{complaint_id}/status"
            response = await self._make_request("GET", endpoint)
            
            return {
                "status": response.get("status"),
                "last_updated": response.get("last_updated"),
                "assigned_department": response.get("assigned_department"),
                "assigned_officer": response.get("assigned_officer"),
                "estimated_resolution": response.get("estimated_resolution"),
                "progress_notes": response.get("progress_notes", [])
            }
            
        except Exception as e:
            logger.error(f"Error fetching complaint status: {e}")
            return {
                "status": "unknown",
                "last_updated": None,
                "assigned_department": None,
                "estimated_resolution": None,
                "progress_notes": []
            }
    
    async def validate_sso_token(self, token: str) -> Dict:
        """Validate SSO token with municipal authentication system."""
        try:
            logger.info("Validating SSO token")
            
            validation_data = {"token": token}
            response = await self._make_request("POST", "/api/v1/auth/validate", validation_data)
            
            return {
                "valid": response.get("valid", False),
                "user_id": response.get("user_id"),
                "role": response.get("role"),
                "department": response.get("department"),
                "permissions": response.get("permissions", [])
            }
            
        except Exception as e:
            logger.error(f"Error validating SSO token: {e}")
            return {"valid": False, "error": str(e)}

    async def test_connection(self) -> Dict:
        """Test connection to municipal API."""
        try:
            logger.info("Testing connection to municipal API")
            
            # Try a simple GET request to check connectivity
            response = await self._make_request("GET", "/api/v1/health")
            
            return {
                "success": True,
                "status": "connected",
                "api_version": response.get("version"),
                "response_time_ms": response.get("response_time")
            }
            
        except Exception as e:
            logger.error(f"Municipal API connection test failed: {e}")
            return {
                "success": False,
                "status": "disconnected",
                "error": str(e)
            }


class DataExporter:
    """Handles data export in various formats for municipal reporting."""
    
    def __init__(self):
        self.supported_formats = ["json", "csv", "xml"]
    
    def export_complaints(self, complaints: List[Dict], format: str = "json") -> str:
        """Export complaints data in specified format."""
        if format not in self.supported_formats:
            raise ValueError(f"Unsupported format: {format}. Supported: {self.supported_formats}")
        
        if format == "json":
            return self._export_json(complaints)
        elif format == "csv":
            return self._export_csv(complaints)
        elif format == "xml":
            return self._export_xml(complaints)
    
    def _export_json(self, complaints: List[Dict]) -> str:
        """Export complaints as JSON."""
        export_data = {
            "export_timestamp": datetime.utcnow().isoformat(),
            "total_complaints": len(complaints),
            "complaints": complaints
        }
        return json.dumps(export_data, indent=2, default=str)
    
    def _export_csv(self, complaints: List[Dict]) -> str:
        """Export complaints as CSV."""
        if not complaints:
            return "No complaints to export"
        
        # Get all unique keys from all complaints
        all_keys = set()
        for complaint in complaints:
            all_keys.update(complaint.keys())
        
        # Create CSV header
        csv_lines = [",".join(sorted(all_keys))]
        
        # Add data rows
        for complaint in complaints:
            row = []
            for key in sorted(all_keys):
                value = complaint.get(key, "")
                # Escape commas and quotes in CSV
                if isinstance(value, str):
                    value = value.replace('"', '""')
                    if "," in value or '"' in value:
                        value = f'"{value}"'
                row.append(str(value))
            csv_lines.append(",".join(row))
        
        return "\n".join(csv_lines)
    
    def _export_xml(self, complaints: List[Dict]) -> str:
        """Export complaints as XML."""
        xml_lines = ['<?xml version="1.0" encoding="UTF-8"?>']
        xml_lines.append('<complaints>')
        xml_lines.append(f'  <export_timestamp>{datetime.utcnow().isoformat()}</export_timestamp>')
        xml_lines.append(f'  <total_count>{len(complaints)}</total_count>')
        xml_lines.append('  <complaint_list>')
        
        for complaint in complaints:
            xml_lines.append('    <complaint>')
            for key, value in complaint.items():
                # Escape XML special characters
                if isinstance(value, str):
                    value = value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                xml_lines.append(f'      <{key}>{value}</{key}>')
            xml_lines.append('    </complaint>')
        
        xml_lines.append('  </complaint_list>')
        xml_lines.append('</complaints>')
        
        return "\n".join(xml_lines)


# Global integration instances
municipal_integration = MunicipalIntegration()
data_exporter = DataExporter()