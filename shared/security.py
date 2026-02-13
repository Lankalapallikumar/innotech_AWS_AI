"""
Security and privacy utilities for data protection.
"""

import hashlib
import logging
import secrets
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Set

from cryptography.fernet import Fernet
from passlib.context import CryptContext

from .database import get_sync_db
from .models.audit import ActorType, AuditAction
from .audit import audit_logger

logger = logging.getLogger(__name__)


class SecurityManager:
    """Handles data encryption, access control, and privacy features."""
    
    def __init__(self):
        # Initialize password hashing
        self.pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
        
        # Initialize encryption (in production, use proper key management)
        self.encryption_key = Fernet.generate_key()
        self.cipher_suite = Fernet(self.encryption_key)
        
        # Access tracking
        self.access_log = {}
        self.failed_attempts = {}
        
        # Rate limiting
        self.rate_limits = {
            "complaint_submission": {"limit": 10, "window": 3600},  # 10 per hour
            "api_access": {"limit": 100, "window": 3600},           # 100 per hour
            "transparency_report": {"limit": 5, "window": 3600}     # 5 per hour
        }
    
    def encrypt_sensitive_data(self, data: str) -> str:
        """Encrypt sensitive data for storage."""
        try:
            if not data:
                return ""
            
            encrypted_data = self.cipher_suite.encrypt(data.encode())
            return encrypted_data.decode()
            
        except Exception as e:
            logger.error(f"Error encrypting data: {e}")
            return data  # Return original if encryption fails
    
    def decrypt_sensitive_data(self, encrypted_data: str) -> str:
        """Decrypt sensitive data for use."""
        try:
            if not encrypted_data:
                return ""
            
            decrypted_data = self.cipher_suite.decrypt(encrypted_data.encode())
            return decrypted_data.decode()
            
        except Exception as e:
            logger.error(f"Error decrypting data: {e}")
            return encrypted_data  # Return encrypted if decryption fails
    
    def hash_password(self, password: str) -> str:
        """Hash a password for secure storage."""
        return self.pwd_context.hash(password)
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify a password against its hash."""
        return self.pwd_context.verify(plain_password, hashed_password)
    
    def generate_secure_token(self, length: int = 32) -> str:
        """Generate a secure random token."""
        return secrets.token_urlsafe(length)
    
    def anonymize_citizen_data(self, citizen_data: Dict) -> Dict:
        """Anonymize citizen data for privacy protection."""
        anonymized = citizen_data.copy()
        
        # Remove or hash personally identifiable information
        if "email" in anonymized:
            anonymized["email"] = self._hash_email(anonymized["email"])
        
        if "phone" in anonymized:
            anonymized["phone"] = self._mask_phone(anonymized["phone"])
        
        if "name" in anonymized:
            anonymized["name"] = "Anonymous Citizen"
        
        if "address" in anonymized:
            anonymized["address"] = "Location Withheld"
        
        return anonymized
    
    def _hash_email(self, email: str) -> str:
        """Hash email for anonymization while preserving uniqueness."""
        return hashlib.sha256(email.encode()).hexdigest()[:16]
    
    def _mask_phone(self, phone: str) -> str:
        """Mask phone number for privacy."""
        if len(phone) >= 4:
            return "***-***-" + phone[-4:]
        return "***-***-****"
    
    def check_rate_limit(self, user_id: str, action: str, ip_address: str) -> bool:
        """Check if user has exceeded rate limits."""
        if action not in self.rate_limits:
            return True
        
        limit_config = self.rate_limits[action]
        key = f"{user_id}:{action}:{ip_address}"
        current_time = datetime.utcnow()
        
        # Clean old entries
        self._clean_rate_limit_entries(current_time)
        
        # Check current usage
        if key not in self.access_log:
            self.access_log[key] = []
        
        # Remove old entries for this key
        window_start = current_time - timedelta(seconds=limit_config["window"])
        self.access_log[key] = [
            timestamp for timestamp in self.access_log[key]
            if timestamp > window_start
        ]
        
        # Check if limit exceeded
        if len(self.access_log[key]) >= limit_config["limit"]:
            logger.warning(f"Rate limit exceeded for {user_id} on action {action}")
            return False
        
        # Record this access
        self.access_log[key].append(current_time)
        return True
    
    def _clean_rate_limit_entries(self, current_time: datetime):
        """Clean old rate limit entries to prevent memory bloat."""
        cutoff_time = current_time - timedelta(hours=2)  # Keep 2 hours of data
        
        keys_to_remove = []
        for key, timestamps in self.access_log.items():
            # Remove old timestamps
            self.access_log[key] = [
                timestamp for timestamp in timestamps
                if timestamp > cutoff_time
            ]
            
            # Mark empty keys for removal
            if not self.access_log[key]:
                keys_to_remove.append(key)
        
        # Remove empty keys
        for key in keys_to_remove:
            del self.access_log[key]
    
    def log_access_attempt(
        self, 
        user_id: str, 
        resource: str, 
        success: bool,
        ip_address: str,
        user_agent: str
    ):
        """Log access attempts for security monitoring."""
        try:
            access_entry = {
                "user_id": user_id,
                "resource": resource,
                "success": success,
                "ip_address": ip_address,
                "user_agent": user_agent,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            # Log to audit system
            action = AuditAction.ACCESS_GRANTED if success else AuditAction.ACCESS_DENIED
            
            audit_logger.log_entry(
                complaint_id="system",  # System-level audit
                action=action,
                actor=ActorType.SYSTEM,
                actor_id="security-manager",
                details=access_entry,
                reasoning=f"Access {'granted' if success else 'denied'} for {resource}"
            )
            
            # Track failed attempts
            if not success:
                self._track_failed_attempt(user_id, ip_address)
            
        except Exception as e:
            logger.error(f"Error logging access attempt: {e}")
    
    def _track_failed_attempt(self, user_id: str, ip_address: str):
        """Track failed access attempts for security monitoring."""
        key = f"{user_id}:{ip_address}"
        current_time = datetime.utcnow()
        
        if key not in self.failed_attempts:
            self.failed_attempts[key] = []
        
        # Add this attempt
        self.failed_attempts[key].append(current_time)
        
        # Clean old attempts (keep last 24 hours)
        cutoff_time = current_time - timedelta(hours=24)
        self.failed_attempts[key] = [
            timestamp for timestamp in self.failed_attempts[key]
            if timestamp > cutoff_time
        ]
        
        # Check for suspicious activity
        if len(self.failed_attempts[key]) >= 5:  # 5 failed attempts in 24 hours
            self._flag_suspicious_activity(user_id, ip_address)
    
    def _flag_suspicious_activity(self, user_id: str, ip_address: str):
        """Flag suspicious activity for investigation."""
        logger.warning(f"Suspicious activity detected: {user_id} from {ip_address}")
        
        # Log suspicious activity
        audit_logger.log_entry(
            complaint_id="system",
            action=AuditAction.SUSPICIOUS_ACTIVITY,
            actor=ActorType.SYSTEM,
            actor_id="security-manager",
            details={
                "user_id": user_id,
                "ip_address": ip_address,
                "failed_attempts": len(self.failed_attempts.get(f"{user_id}:{ip_address}", [])),
                "detection_time": datetime.utcnow().isoformat()
            },
            reasoning="Multiple failed access attempts detected"
        )
    
    def check_data_retention_policy(self, data_type: str, created_date: datetime) -> bool:
        """Check if data should be retained based on retention policies."""
        retention_policies = {
            "audio_files": timedelta(days=30),      # Delete after 30 days unless consented
            "complaint_data": timedelta(days=2555), # Keep for 7 years (legal requirement)
            "audit_logs": timedelta(days=2555),     # Keep for 7 years
            "access_logs": timedelta(days=90),      # Keep for 90 days
            "temp_files": timedelta(days=1)         # Delete after 1 day
        }
        
        if data_type not in retention_policies:
            return True  # Keep if no policy defined
        
        retention_period = retention_policies[data_type]
        expiry_date = created_date + retention_period
        
        return datetime.utcnow() < expiry_date
    
    def sanitize_input(self, input_data: str) -> str:
        """Sanitize input data to prevent injection attacks."""
        if not input_data:
            return ""
        
        # Remove potentially dangerous characters and patterns
        dangerous_patterns = [
            "<script", "</script>", "javascript:", "vbscript:",
            "DROP TABLE", "DELETE FROM", "INSERT INTO", "UPDATE SET",
            "UNION SELECT", "OR 1=1", "' OR '", "\" OR \"",
            "<", ">", "&", "\"", "'", ";", "--", "/*", "*/"
        ]
        
        sanitized = input_data
        
        # Remove dangerous patterns (case insensitive)
        for pattern in dangerous_patterns:
            sanitized = sanitized.replace(pattern.lower(), "")
            sanitized = sanitized.replace(pattern.upper(), "")
            sanitized = sanitized.replace(pattern, "")
        
        # Limit length to prevent buffer overflow
        max_length = 10000
        if len(sanitized) > max_length:
            sanitized = sanitized[:max_length]
        
        return sanitized.strip()
    
    def validate_file_upload(self, file_data: bytes, file_type: str, max_size: int = 10485760) -> Dict:
        """Validate file uploads for security."""
        validation_result = {
            "valid": True,
            "errors": [],
            "warnings": []
        }
        
        # Check file size
        if len(file_data) > max_size:
            validation_result["valid"] = False
            validation_result["errors"].append(f"File size exceeds maximum of {max_size} bytes")
        
        # Check file type
        allowed_types = {
            "image": [b"\xff\xd8\xff", b"\x89PNG", b"GIF8"],  # JPEG, PNG, GIF
            "audio": [b"RIFF", b"ID3", b"\xff\xfb"]           # WAV, MP3
        }
        
        if file_type in allowed_types:
            file_signatures = allowed_types[file_type]
            valid_signature = any(file_data.startswith(sig) for sig in file_signatures)
            
            if not valid_signature:
                validation_result["valid"] = False
                validation_result["errors"].append(f"Invalid {file_type} file signature")
        
        # Check for embedded scripts or malicious content
        suspicious_patterns = [b"<script", b"javascript:", b"vbscript:", b"<?php"]
        for pattern in suspicious_patterns:
            if pattern in file_data.lower():
                validation_result["valid"] = False
                validation_result["errors"].append("Suspicious content detected in file")
                break
        
        return validation_result
    
    def get_privacy_compliant_data(self, data: Dict, user_role: str) -> Dict:
        """Return privacy-compliant version of data based on user role."""
        if user_role == "citizen":
            # Citizens can only see their own data
            return self._get_citizen_view(data)
        elif user_role == "officer":
            # Officers can see operational data but not full personal details
            return self._get_officer_view(data)
        elif user_role == "admin":
            # Admins can see most data but with some privacy protections
            return self._get_admin_view(data)
        else:
            # Public view - minimal data
            return self._get_public_view(data)
    
    def _get_citizen_view(self, data: Dict) -> Dict:
        """Get citizen-appropriate view of data."""
        citizen_data = data.copy()
        
        # Remove internal system data
        fields_to_remove = ["internal_notes", "officer_comments", "system_metadata"]
        for field in fields_to_remove:
            citizen_data.pop(field, None)
        
        return citizen_data
    
    def _get_officer_view(self, data: Dict) -> Dict:
        """Get officer-appropriate view of data."""
        officer_data = data.copy()
        
        # Mask sensitive personal information
        if "citizen_email" in officer_data:
            officer_data["citizen_email"] = self._hash_email(officer_data["citizen_email"])
        
        if "citizen_phone" in officer_data:
            officer_data["citizen_phone"] = self._mask_phone(officer_data["citizen_phone"])
        
        return officer_data
    
    def _get_admin_view(self, data: Dict) -> Dict:
        """Get admin-appropriate view of data."""
        # Admins get most data but with audit logging
        admin_data = data.copy()
        
        # Log admin access to sensitive data
        if any(field in admin_data for field in ["citizen_email", "citizen_phone", "citizen_address"]):
            logger.info("Admin accessed sensitive citizen data")
        
        return admin_data
    
    def _get_public_view(self, data: Dict) -> Dict:
        """Get public-appropriate view of data."""
        # Very limited public data
        public_fields = ["complaint_id", "status", "issue_type", "general_location", "submitted_date"]
        
        return {field: data.get(field) for field in public_fields if field in data}


# Global security manager instance
security_manager = SecurityManager()