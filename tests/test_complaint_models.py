"""
Unit tests for complaint data models and validation schemas.
"""

import pytest
from datetime import datetime
from pathlib import Path
from typing import List
from uuid import uuid4

from pydantic import ValidationError

from shared.models.complaint import (
    GPSCoordinates,
    FileUpload,
    ImageUpload,
    AudioUpload,
    ComplaintCreate,
    ComplaintSubmissionResponse,
    ComplaintValidationResponse,
    FileValidationResult,
    FileType,
)
from shared.validation import (
    FileValidator,
    GPSValidator,
    ContentValidator,
    create_validation_error,
)


class TestGPSCoordinates:
    """Test GPS coordinate validation."""
    
    def test_valid_coordinates(self):
        """Test valid GPS coordinates."""
        coords = GPSCoordinates(
            latitude=37.7749,
            longitude=-122.4194,
            accuracy=5.0
        )
        assert coords.latitude == 37.7749
        assert coords.longitude == -122.4194
        assert coords.accuracy == 5.0
    
    def test_coordinate_precision_limiting(self):
        """Test coordinate precision is limited to 6 decimal places."""
        coords = GPSCoordinates(
            latitude=37.77491234567,
            longitude=-122.41941234567
        )
        assert coords.latitude == 37.774912
        assert coords.longitude == -122.419412
    
    def test_null_island_rejection(self):
        """Test rejection of coordinates too close to null island."""
        with pytest.raises(ValidationError) as exc_info:
            GPSCoordinates(latitude=0.0000001, longitude=0.0000001)
        
        assert "null island" in str(exc_info.value)
    
    def test_exact_zero_coordinates_allowed(self):
        """Test that exact 0,0 coordinates are allowed for testing."""
        # This should work for testing purposes
        coords = GPSCoordinates(latitude=0.0, longitude=0.0)
        assert coords.latitude == 0.0
        assert coords.longitude == 0.0
    
    def test_latitude_range_validation(self):
        """Test latitude range validation."""
        # Valid range
        GPSCoordinates(latitude=89, longitude=1)  # Use non-zero longitude
        GPSCoordinates(latitude=-89, longitude=1)
        
        # Invalid range
        with pytest.raises(ValidationError):
            GPSCoordinates(latitude=91, longitude=1)
        
        with pytest.raises(ValidationError):
            GPSCoordinates(latitude=-91, longitude=1)
    
    def test_longitude_range_validation(self):
        """Test longitude range validation."""
        # Valid range
        GPSCoordinates(latitude=1, longitude=180)  # Use non-zero latitude
        GPSCoordinates(latitude=1, longitude=-180)
        
        # Invalid range
        with pytest.raises(ValidationError):
            GPSCoordinates(latitude=1, longitude=181)
        
        with pytest.raises(ValidationError):
            GPSCoordinates(latitude=1, longitude=-181)
    
    def test_polar_region_warning(self):
        """Test warning for polar region coordinates."""
        with pytest.raises(ValidationError) as exc_info:
            GPSCoordinates(latitude=90, longitude=1)
        
        assert "polar region" in str(exc_info.value)
    
    def test_identical_coordinates_validation(self):
        """Test validation of identical lat/lon coordinates."""
        with pytest.raises(ValidationError) as exc_info:
            GPSCoordinates(latitude=45.5, longitude=45.5)
        
        assert "identical" in str(exc_info.value)
    
    def test_accuracy_validation(self):
        """Test GPS accuracy validation."""
        # Valid accuracy
        GPSCoordinates(latitude=37.7749, longitude=-122.4194, accuracy=10.0)
        
        # Invalid accuracy (too high)
        with pytest.raises(ValidationError) as exc_info:
            GPSCoordinates(latitude=37.7749, longitude=-122.4194, accuracy=1500.0)
        
        assert "too low" in str(exc_info.value)
    
    def test_optional_fields(self):
        """Test optional GPS fields."""
        coords = GPSCoordinates(
            latitude=37.7749,
            longitude=-122.4194,
            altitude=100.5,
            heading=45.0,
            speed=2.5
        )
        assert coords.altitude == 100.5
        assert coords.heading == 45.0
        assert coords.speed == 2.5


class TestFileUpload:
    """Test file upload validation."""
    
    def test_valid_image_upload(self):
        """Test valid image upload."""
        upload = FileUpload(
            filename="test_image.jpg",
            content_type="image/jpeg",
            size_bytes=1024000,  # 1MB
            width=1920,
            height=1080
        )
        assert upload.filename == "test_image.jpg"
        assert upload.content_type == "image/jpeg"
        assert upload.size_bytes == 1024000
    
    def test_valid_audio_upload(self):
        """Test valid audio upload."""
        upload = FileUpload(
            filename="test_audio.mp3",
            content_type="audio/mpeg",
            size_bytes=5120000,  # 5MB
            duration_seconds=30.5,
            sample_rate=44100
        )
        assert upload.filename == "test_audio.mp3"
        assert upload.content_type == "audio/mpeg"
        assert upload.duration_seconds == 30.5
    
    def test_filename_validation(self):
        """Test filename validation."""
        # Valid filename
        FileUpload(
            filename="valid_file-name_123.jpg",
            content_type="image/jpeg",
            size_bytes=1000
        )
        
        # Invalid filename (path traversal)
        with pytest.raises(ValidationError) as exc_info:
            FileUpload(
                filename="../../../etc/passwd",
                content_type="image/jpeg",
                size_bytes=1000
            )
        assert "path characters" in str(exc_info.value)
        
        # Invalid filename (special characters)
        with pytest.raises(ValidationError) as exc_info:
            FileUpload(
                filename="file<script>.jpg",
                content_type="image/jpeg",
                size_bytes=1000
            )
        assert "invalid characters" in str(exc_info.value)
    
    def test_content_type_validation(self):
        """Test content type validation."""
        # Valid content type
        FileUpload(
            filename="test.jpg",
            content_type="image/jpeg",
            size_bytes=1000
        )
        
        # Invalid content type
        with pytest.raises(ValidationError) as exc_info:
            FileUpload(
                filename="test.exe",
                content_type="application/x-executable",
                size_bytes=1000
            )
        assert "Unsupported file type" in str(exc_info.value)
    
    def test_file_size_validation(self):
        """Test file size validation."""
        # Image too large
        with pytest.raises(ValidationError) as exc_info:
            FileUpload(
                filename="huge_image.jpg",
                content_type="image/jpeg",
                size_bytes=15 * 1024 * 1024  # 15MB
            )
        assert "too large" in str(exc_info.value)
        
        # Audio too large
        with pytest.raises(ValidationError) as exc_info:
            FileUpload(
                filename="huge_audio.mp3",
                content_type="audio/mpeg",
                size_bytes=60 * 1024 * 1024  # 60MB
            )
        assert "too large" in str(exc_info.value)
        
        # File too small
        with pytest.raises(ValidationError) as exc_info:
            FileUpload(
                filename="tiny.jpg",
                content_type="image/jpeg",
                size_bytes=50  # 50 bytes
            )
        assert "empty or corrupted" in str(exc_info.value)
    
    def test_image_dimension_validation(self):
        """Test image dimension validation."""
        # Valid dimensions
        FileUpload(
            filename="test.jpg",
            content_type="image/jpeg",
            size_bytes=1000,
            width=1920,
            height=1080
        )
        
        # Too small
        with pytest.raises(ValidationError) as exc_info:
            FileUpload(
                filename="tiny.jpg",
                content_type="image/jpeg",
                size_bytes=1000,
                width=50,
                height=50
            )
        assert "too low" in str(exc_info.value)
        
        # Too large
        with pytest.raises(ValidationError) as exc_info:
            FileUpload(
                filename="huge.jpg",
                content_type="image/jpeg",
                size_bytes=1000,
                width=10000,
                height=10000
            )
        assert "too high" in str(exc_info.value)
        
        # Unusual aspect ratio
        with pytest.raises(ValidationError) as exc_info:
            FileUpload(
                filename="weird.jpg",
                content_type="image/jpeg",
                size_bytes=1000,
                width=5000,
                height=100
            )
        assert "aspect ratio" in str(exc_info.value)
    
    def test_audio_duration_validation(self):
        """Test audio duration validation."""
        # Valid duration
        FileUpload(
            filename="test.mp3",
            content_type="audio/mpeg",
            size_bytes=1000,
            duration_seconds=30.0
        )
        
        # Too short
        with pytest.raises(ValidationError) as exc_info:
            FileUpload(
                filename="short.mp3",
                content_type="audio/mpeg",
                size_bytes=1000,
                duration_seconds=0.5
            )
        assert "too short" in str(exc_info.value)
        
        # Too long
        with pytest.raises(ValidationError) as exc_info:
            FileUpload(
                filename="long.mp3",
                content_type="audio/mpeg",
                size_bytes=1000,
                duration_seconds=400.0
            )
        assert "too long" in str(exc_info.value)


class TestImageUpload:
    """Test specialized image upload validation."""
    
    def test_valid_image_upload(self):
        """Test valid image upload."""
        upload = ImageUpload(
            filename="test.jpg",
            content_type="image/jpeg",
            size_bytes=1000,
            width=1920,
            height=1080
        )
        assert upload.width == 1920
        assert upload.height == 1080
    
    def test_non_image_content_type_rejection(self):
        """Test rejection of non-image content types."""
        with pytest.raises(ValidationError) as exc_info:
            ImageUpload(
                filename="test.mp3",
                content_type="audio/mpeg",
                size_bytes=1000,
                width=1920,
                height=1080
            )
        assert "image format" in str(exc_info.value)


class TestAudioUpload:
    """Test specialized audio upload validation."""
    
    def test_valid_audio_upload(self):
        """Test valid audio upload."""
        upload = AudioUpload(
            filename="test.mp3",
            content_type="audio/mpeg",
            size_bytes=1000,
            duration_seconds=30.0,
            sample_rate=44100
        )
        assert upload.duration_seconds == 30.0
        assert upload.sample_rate == 44100
    
    def test_non_audio_content_type_rejection(self):
        """Test rejection of non-audio content types."""
        with pytest.raises(ValidationError) as exc_info:
            AudioUpload(
                filename="test.jpg",
                content_type="image/jpeg",
                size_bytes=1000,
                duration_seconds=30.0
            )
        assert "audio format" in str(exc_info.value)


class TestComplaintCreate:
    """Test complaint creation validation."""
    
    def test_valid_complaint_with_all_fields(self):
        """Test valid complaint with all fields."""
        complaint = ComplaintCreate(
            citizen_id="citizen123",
            location=GPSCoordinates(latitude=37.7749, longitude=-122.4194),
            description="Pothole on Main Street causing traffic issues",
            images=[
                ImageUpload(
                    filename="pothole1.jpg",
                    content_type="image/jpeg",
                    size_bytes=1000,
                    width=1920,
                    height=1080
                )
            ],
            audio_file=AudioUpload(
                filename="description.mp3",
                content_type="audio/mpeg",
                size_bytes=1000,
                duration_seconds=30.0
            ),
            contact_phone="+1-555-123-4567",
            contact_email="citizen@example.com"
        )
        assert complaint.citizen_id == "citizen123"
        assert len(complaint.images) == 1
        assert complaint.audio_file is not None
    
    def test_minimal_valid_complaint(self):
        """Test minimal valid complaint (location + one content type)."""
        # With description only
        complaint = ComplaintCreate(
            citizen_id="citizen123",
            location=GPSCoordinates(latitude=37.7749, longitude=-122.4194),
            description="Issue description"
        )
        assert complaint.description == "Issue description"
        
        # With image only
        complaint = ComplaintCreate(
            citizen_id="citizen123",
            location=GPSCoordinates(latitude=37.7749, longitude=-122.4194),
            images=[
                ImageUpload(
                    filename="issue.jpg",
                    content_type="image/jpeg",
                    size_bytes=1000,
                    width=1920,
                    height=1080
                )
            ]
        )
        assert len(complaint.images) == 1
    
    def test_citizen_id_validation(self):
        """Test citizen ID validation."""
        # Valid citizen ID
        ComplaintCreate(
            citizen_id="valid_citizen.123@domain",
            location=GPSCoordinates(latitude=37.7749, longitude=-122.4194),
            description="This is a valid test description"
        )
        
        # Empty citizen ID
        with pytest.raises(ValidationError) as exc_info:
            ComplaintCreate(
                citizen_id="",
                location=GPSCoordinates(latitude=37.7749, longitude=-122.4194),
                description="This is a valid test description"
            )
        assert "at least 1 character" in str(exc_info.value)
        
        # Invalid characters
        with pytest.raises(ValidationError) as exc_info:
            ComplaintCreate(
                citizen_id="citizen<script>",
                location=GPSCoordinates(latitude=37.7749, longitude=-122.4194),
                description="This is a valid test description"
            )
        assert "invalid characters" in str(exc_info.value)
    
    def test_description_validation(self):
        """Test description validation."""
        # Valid description
        ComplaintCreate(
            citizen_id="citizen123",
            location=GPSCoordinates(latitude=37.7749, longitude=-122.4194),
            description="This is a detailed description of the civic issue I encountered."
        )
        
        # Too short description
        with pytest.raises(ValidationError) as exc_info:
            ComplaintCreate(
                citizen_id="citizen123",
                location=GPSCoordinates(latitude=37.7749, longitude=-122.4194),
                description="Short"
            )
        assert "too short" in str(exc_info.value)
        
        # Spam-like description
        with pytest.raises(ValidationError) as exc_info:
            ComplaintCreate(
                citizen_id="citizen123",
                location=GPSCoordinates(latitude=37.7749, longitude=-122.4194),
                description="aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
            )
        assert "spam" in str(exc_info.value)
    
    def test_contact_validation(self):
        """Test contact information validation."""
        # Valid phone
        ComplaintCreate(
            citizen_id="citizen123",
            location=GPSCoordinates(latitude=37.7749, longitude=-122.4194),
            description="This is a valid test description",
            contact_phone="+1-555-123-4567"
        )
        
        # Invalid phone
        with pytest.raises(ValidationError) as exc_info:
            ComplaintCreate(
                citizen_id="citizen123",
                location=GPSCoordinates(latitude=37.7749, longitude=-122.4194),
                description="This is a valid test description",
                contact_phone="not-a-phone"
            )
        assert "digits" in str(exc_info.value)
        
        # Valid email
        ComplaintCreate(
            citizen_id="citizen123",
            location=GPSCoordinates(latitude=37.7749, longitude=-122.4194),
            description="This is a valid test description",
            contact_email="test@example.com"
        )
        
        # Invalid email
        with pytest.raises(ValidationError) as exc_info:
            ComplaintCreate(
                citizen_id="citizen123",
                location=GPSCoordinates(latitude=37.7749, longitude=-122.4194),
                description="This is a valid test description",
                contact_email="not-an-email"
            )
        assert "Invalid email" in str(exc_info.value)
    
    def test_image_limit_validation(self):
        """Test maximum image limit validation."""
        # Create 6 images (exceeds limit of 5)
        images = [
            ImageUpload(
                filename=f"image{i}.jpg",
                content_type="image/jpeg",
                size_bytes=1000,
                width=1920,
                height=1080
            )
            for i in range(6)
        ]
        
        with pytest.raises(ValidationError) as exc_info:
            ComplaintCreate(
                citizen_id="citizen123",
                location=GPSCoordinates(latitude=37.7749, longitude=-122.4194),
                images=images
            )
        assert "at most 5 items" in str(exc_info.value)
    
    def test_duplicate_filename_validation(self):
        """Test duplicate filename validation."""
        images = [
            ImageUpload(
                filename="same_name.jpg",
                content_type="image/jpeg",
                size_bytes=1000,
                width=1920,
                height=1080
            ),
            ImageUpload(
                filename="same_name.jpg",
                content_type="image/jpeg",
                size_bytes=2000,
                width=1920,
                height=1080
            )
        ]
        
        with pytest.raises(ValidationError) as exc_info:
            ComplaintCreate(
                citizen_id="citizen123",
                location=GPSCoordinates(latitude=37.7749, longitude=-122.4194),
                images=images
            )
        assert "Duplicate" in str(exc_info.value)
    
    def test_insufficient_content_validation(self):
        """Test validation requiring at least one content type."""
        with pytest.raises(ValidationError) as exc_info:
            ComplaintCreate(
                citizen_id="citizen123",
                location=GPSCoordinates(latitude=37.7749, longitude=-122.4194)
                # No description, images, or audio
            )
        assert "at least one" in str(exc_info.value)


class TestValidationUtilities:
    """Test validation utility functions."""
    
    def test_gps_validator(self):
        """Test GPS validation utility."""
        # Valid coordinates
        valid, errors = GPSValidator.validate_coordinates(37.7749, -122.4194)
        assert valid
        assert len(errors) == 0
        
        # Invalid coordinates
        valid, errors = GPSValidator.validate_coordinates(0.0, 0.0)
        assert not valid
        assert len(errors) > 0
        assert "null island" in errors[0]
    
    def test_content_validator(self):
        """Test content validation utility."""
        # Valid text
        valid, errors = ContentValidator.validate_text_content("This is a valid description of an issue.")
        assert valid
        assert len(errors) == 0
        
        # Spam text
        valid, errors = ContentValidator.validate_text_content("aaaaaaaaaaaaaaaaaaaaaaaaa")
        assert not valid
        assert len(errors) > 0
        assert "spam" in errors[0]
    
    def test_create_validation_error(self):
        """Test validation error creation utility."""
        error = create_validation_error(
            field="test_field",
            message="Test error message",
            code="TEST_ERROR",
            value="invalid_value"
        )
        assert error.field == "test_field"
        assert error.message == "Test error message"
        assert error.code == "TEST_ERROR"
        assert error.value == "invalid_value"


if __name__ == "__main__":
    pytest.main([__file__])