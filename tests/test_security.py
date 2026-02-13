"""
Tests for security and privacy functionality.
"""

import pytest
from datetime import datetime, timedelta

from shared.security import SecurityManager


class TestSecurityManager:
    """Test the security manager functionality."""
    
    def test_security_manager_initialization(self):
        """Test security manager initialization."""
        manager = SecurityManager()
        assert manager is not None
        assert manager.pwd_context is not None
        assert manager.cipher_suite is not None
    
    def test_password_hashing_and_verification(self):
        """Test password hashing and verification."""
        manager = SecurityManager()
        
        password = "test_password_123"
        hashed = manager.hash_password(password)
        
        # Hash should be different from original
        assert hashed != password
        assert len(hashed) > 20  # Bcrypt hashes are long
        
        # Verification should work
        assert manager.verify_password(password, hashed) == True
        assert manager.verify_password("wrong_password", hashed) == False
    
    def test_data_encryption_and_decryption(self):
        """Test data encryption and decryption."""
        manager = SecurityManager()
        
        sensitive_data = "citizen@example.com"
        encrypted = manager.encrypt_sensitive_data(sensitive_data)
        
        # Encrypted data should be different
        assert encrypted != sensitive_data
        assert len(encrypted) > len(sensitive_data)
        
        # Decryption should recover original
        decrypted = manager.decrypt_sensitive_data(encrypted)
        assert decrypted == sensitive_data
        
        # Empty data handling
        assert manager.encrypt_sensitive_data("") == ""
        assert manager.decrypt_sensitive_data("") == ""
    
    def test_secure_token_generation(self):
        """Test secure token generation."""
        manager = SecurityManager()
        
        token1 = manager.generate_secure_token()
        token2 = manager.generate_secure_token()
        
        # Tokens should be different
        assert token1 != token2
        assert len(token1) > 20  # Should be reasonably long
        
        # Custom length
        short_token = manager.generate_secure_token(16)
        assert len(short_token) >= 16
    
    def test_citizen_data_anonymization(self):
        """Test citizen data anonymization."""
        manager = SecurityManager()
        
        citizen_data = {
            "name": "John Doe",
            "email": "john.doe@example.com",
            "phone": "555-123-4567",
            "address": "123 Main St, City",
            "complaint_id": "comp-123"
        }
        
        anonymized = manager.anonymize_citizen_data(citizen_data)
        
        # Personal data should be anonymized
        assert anonymized["name"] == "Anonymous Citizen"
        assert anonymized["address"] == "Location Withheld"
        assert anonymized["email"] != citizen_data["email"]  # Should be hashed
        assert anonymized["phone"] != citizen_data["phone"]  # Should be masked
        assert "***" in anonymized["phone"]
        
        # Non-personal data should remain
        assert anonymized["complaint_id"] == citizen_data["complaint_id"]
    
    def test_rate_limiting(self):
        """Test rate limiting functionality."""
        manager = SecurityManager()
        
        user_id = "test_user"
        action = "complaint_submission"
        ip_address = "192.168.1.1"
        
        # First few requests should be allowed
        for i in range(5):
            assert manager.check_rate_limit(user_id, action, ip_address) == True
        
        # Should still be within limit
        assert manager.check_rate_limit(user_id, action, ip_address) == True
    
    def test_input_sanitization(self):
        """Test input sanitization."""
        manager = SecurityManager()
        
        # Test dangerous input
        dangerous_input = "<script>alert('xss')</script>; DROP TABLE users; --"
        sanitized = manager.sanitize_input(dangerous_input)
        
        assert "<script>" not in sanitized
        assert "DROP TABLE" not in sanitized
        assert "--" not in sanitized
        
        # Test normal input
        normal_input = "This is a normal complaint about potholes."
        sanitized_normal = manager.sanitize_input(normal_input)
        assert sanitized_normal == normal_input
        
        # Test empty input
        assert manager.sanitize_input("") == ""
        assert manager.sanitize_input(None) == ""
    
    def test_file_upload_validation(self):
        """Test file upload validation."""
        manager = SecurityManager()
        
        # Test valid JPEG
        jpeg_header = b"\xff\xd8\xff\xe0\x00\x10JFIF"
        result = manager.validate_file_upload(jpeg_header, "image")
        assert result["valid"] == True
        assert len(result["errors"]) == 0
        
        # Test invalid file (wrong signature)
        invalid_data = b"This is not an image file"
        result = manager.validate_file_upload(invalid_data, "image")
        assert result["valid"] == False
        assert len(result["errors"]) > 0
        
        # Test file too large
        large_data = b"x" * (11 * 1024 * 1024)  # 11MB
        result = manager.validate_file_upload(large_data, "image")
        assert result["valid"] == False
        assert "size exceeds" in result["errors"][0]
        
        # Test suspicious content
        suspicious_data = b"\xff\xd8\xff\xe0<script>alert('xss')</script>"
        result = manager.validate_file_upload(suspicious_data, "image")
        assert result["valid"] == False
        assert "Suspicious content" in result["errors"][0]
    
    def test_data_retention_policy(self):
        """Test data retention policy checking."""
        manager = SecurityManager()
        
        current_time = datetime.utcnow()
        
        # Recent audio file should be retained
        recent_date = current_time - timedelta(days=10)
        assert manager.check_data_retention_policy("audio_files", recent_date) == True
        
        # Old audio file should be deleted
        old_date = current_time - timedelta(days=40)
        assert manager.check_data_retention_policy("audio_files", old_date) == False
        
        # Complaint data should be retained for long time
        old_complaint_date = current_time - timedelta(days=365)
        assert manager.check_data_retention_policy("complaint_data", old_complaint_date) == True
        
        # Unknown data type should be retained
        assert manager.check_data_retention_policy("unknown_type", old_date) == True
    
    def test_privacy_compliant_data_views(self):
        """Test privacy-compliant data views for different user roles."""
        manager = SecurityManager()
        
        full_data = {
            "complaint_id": "comp-123",
            "citizen_email": "citizen@example.com",
            "citizen_phone": "555-123-4567",
            "internal_notes": "Officer notes here",
            "status": "open",
            "issue_type": "roads"
        }
        
        # Citizen view should remove internal data
        citizen_view = manager.get_privacy_compliant_data(full_data, "citizen")
        assert "internal_notes" not in citizen_view
        assert citizen_view["complaint_id"] == full_data["complaint_id"]
        
        # Officer view should mask personal data
        officer_view = manager.get_privacy_compliant_data(full_data, "officer")
        assert officer_view["citizen_email"] != full_data["citizen_email"]  # Should be hashed
        assert "***" in officer_view["citizen_phone"]  # Should be masked
        
        # Public view should have minimal data
        public_view = manager.get_privacy_compliant_data(full_data, "public")
        assert "citizen_email" not in public_view
        assert "internal_notes" not in public_view
        assert public_view.get("complaint_id") == full_data["complaint_id"]


def test_email_hashing():
    """Test email hashing for anonymization."""
    manager = SecurityManager()
    
    email1 = "test1@example.com"
    email2 = "test2@example.com"
    
    hash1 = manager._hash_email(email1)
    hash2 = manager._hash_email(email2)
    
    # Hashes should be different for different emails
    assert hash1 != hash2
    
    # Same email should produce same hash
    assert manager._hash_email(email1) == hash1
    
    # Hash should be shorter than full SHA256
    assert len(hash1) == 16


def test_phone_masking():
    """Test phone number masking."""
    manager = SecurityManager()
    
    phone = "555-123-4567"
    masked = manager._mask_phone(phone)
    
    assert masked == "***-***-4567"
    assert "555" not in masked
    assert "123" not in masked
    
    # Short phone number
    short_phone = "123"
    masked_short = manager._mask_phone(short_phone)
    assert masked_short == "***-***-****"