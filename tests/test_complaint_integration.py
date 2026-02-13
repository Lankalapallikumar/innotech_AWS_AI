"""
Integration tests for complaint data models and validation.
"""

import pytest
from datetime import datetime
from uuid import uuid4

from shared.models.complaint import (
    ComplaintCreate,
    ComplaintSubmissionResponse,
    ComplaintResponse,
    GPSCoordinates,
    ImageUpload,
    AudioUpload,
    ComplaintStatus,
    FileType,
)


class TestComplaintIntegration:
    """Integration tests for complete complaint workflow."""
    
    def test_complete_complaint_creation_workflow(self):
        """Test complete complaint creation with all validation."""
        # Create a comprehensive complaint
        complaint_data = ComplaintCreate(
            citizen_id="citizen_12345",
            location=GPSCoordinates(
                latitude=37.7749,
                longitude=-122.4194,
                accuracy=5.0,
                altitude=50.0
            ),
            description="There is a large pothole on Main Street that is causing damage to vehicles. The hole is approximately 2 feet wide and 6 inches deep. It's located right in the middle of the lane, making it impossible to avoid during normal traffic flow.",
            images=[
                ImageUpload(
                    filename="pothole_overview.jpg",
                    content_type="image/jpeg",
                    size_bytes=2048000,  # 2MB
                    width=1920,
                    height=1080
                ),
                ImageUpload(
                    filename="pothole_closeup.jpg",
                    content_type="image/jpeg",
                    size_bytes=1536000,  # 1.5MB
                    width=1600,
                    height=1200
                )
            ],
            audio_file=AudioUpload(
                filename="voice_description.mp3",
                content_type="audio/mpeg",
                size_bytes=1024000,  # 1MB
                duration_seconds=45.5,
                sample_rate=44100
            ),
            contact_phone="+1-555-123-4567",
            contact_email="citizen@example.com",
            device_info="iPhone 14 Pro, iOS 16.5",
            app_version="1.2.3"
        )
        
        # Validate the complaint was created successfully
        assert complaint_data.citizen_id == "citizen_12345"
        assert complaint_data.location.latitude == 37.7749
        assert complaint_data.location.longitude == -122.4194
        assert len(complaint_data.images) == 2
        assert complaint_data.audio_file is not None
        assert complaint_data.contact_phone == "+1-555-123-4567"
        assert complaint_data.contact_email == "citizen@example.com"
        
        # Validate image details
        first_image = complaint_data.images[0]
        assert first_image.filename == "pothole_overview.jpg"
        assert first_image.content_type == "image/jpeg"
        assert first_image.width == 1920
        assert first_image.height == 1080
        
        # Validate audio details
        audio = complaint_data.audio_file
        assert audio.filename == "voice_description.mp3"
        assert audio.content_type == "audio/mpeg"
        assert audio.duration_seconds == 45.5
        assert audio.sample_rate == 44100
    
    def test_minimal_complaint_creation(self):
        """Test minimal complaint with just description."""
        complaint_data = ComplaintCreate(
            citizen_id="minimal_citizen",
            location=GPSCoordinates(latitude=40.7128, longitude=-74.0060),
            description="Street light is out on Oak Avenue near the school."
        )
        
        assert complaint_data.citizen_id == "minimal_citizen"
        assert len(complaint_data.images) == 0
        assert complaint_data.audio_file is None
        assert complaint_data.description is not None
    
    def test_image_only_complaint(self):
        """Test complaint with only images, no description."""
        complaint_data = ComplaintCreate(
            citizen_id="photo_citizen",
            location=GPSCoordinates(latitude=34.0522, longitude=-118.2437),
            images=[
                ImageUpload(
                    filename="garbage_pile.jpg",
                    content_type="image/jpeg",
                    size_bytes=1500000,
                    width=1280,
                    height=960
                )
            ]
        )
        
        assert complaint_data.citizen_id == "photo_citizen"
        assert len(complaint_data.images) == 1
        assert complaint_data.description is None
        assert complaint_data.audio_file is None
    
    def test_audio_only_complaint(self):
        """Test complaint with only audio, no description or images."""
        complaint_data = ComplaintCreate(
            citizen_id="voice_citizen",
            location=GPSCoordinates(latitude=41.8781, longitude=-87.6298),
            audio_file=AudioUpload(
                filename="water_leak_report.wav",
                content_type="audio/wav",
                size_bytes=3000000,  # 3MB
                duration_seconds=60.0,
                sample_rate=22050
            )
        )
        
        assert complaint_data.citizen_id == "voice_citizen"
        assert len(complaint_data.images) == 0
        assert complaint_data.description is None
        assert complaint_data.audio_file is not None
    
    def test_complaint_submission_response_creation(self):
        """Test creation of complaint submission response."""
        response = ComplaintSubmissionResponse(
            complaint_id=uuid4(),
            status=ComplaintStatus.SUBMITTED,
            estimated_processing_time=15,
            tracking_number="CMP-2024-001234",
            submission_timestamp=datetime.now(),
            images_processed=2,
            audio_processed=True,
            next_steps=[
                "Your complaint has been received and assigned ID CMP-2024-001234",
                "Initial processing will begin within 15 minutes",
                "You will receive updates via email and SMS if provided",
                "Expected initial response within 24 hours"
            ],
            contact_methods=[
                "Email notifications to citizen@example.com",
                "SMS updates to +1-555-123-4567",
                "Status available at portal.city.gov/complaints/CMP-2024-001234"
            ]
        )
        
        assert response.status == ComplaintStatus.SUBMITTED
        assert response.estimated_processing_time == 15
        assert response.tracking_number == "CMP-2024-001234"
        assert response.images_processed == 2
        assert response.audio_processed is True
        assert len(response.next_steps) == 4
        assert len(response.contact_methods) == 3
    
    def test_file_type_enum_coverage(self):
        """Test that all file types are properly defined."""
        # Image types
        assert FileType.JPEG == "image/jpeg"
        assert FileType.PNG == "image/png"
        assert FileType.WEBP == "image/webp"
        
        # Audio types
        assert FileType.MP3 == "audio/mpeg"
        assert FileType.WAV == "audio/wav"
        assert FileType.M4A == "audio/mp4"
        assert FileType.OGG == "audio/ogg"
        assert FileType.WEBM == "audio/webm"
    
    def test_gps_coordinates_with_all_fields(self):
        """Test GPS coordinates with all optional fields."""
        coords = GPSCoordinates(
            latitude=37.7749,
            longitude=-122.4194,
            accuracy=3.5,
            altitude=150.0,
            heading=45.0,
            speed=0.0  # Stationary
        )
        
        assert coords.latitude == 37.7749
        assert coords.longitude == -122.4194
        assert coords.accuracy == 3.5
        assert coords.altitude == 150.0
        assert coords.heading == 45.0
        assert coords.speed == 0.0
    
    def test_edge_case_validations(self):
        """Test various edge cases in validation."""
        # Test maximum description length
        long_description = "A" * 2000  # Exactly at the limit
        complaint = ComplaintCreate(
            citizen_id="edge_case_citizen",
            location=GPSCoordinates(latitude=37.7749, longitude=-122.4194),
            description=long_description
        )
        assert len(complaint.description) == 2000
        
        # Test maximum images
        max_images = [
            ImageUpload(
                filename=f"image_{i}.jpg",
                content_type="image/jpeg",
                size_bytes=1000000,
                width=1920,
                height=1080
            )
            for i in range(5)  # Exactly 5 images
        ]
        
        complaint_with_max_images = ComplaintCreate(
            citizen_id="max_images_citizen",
            location=GPSCoordinates(latitude=37.7749, longitude=-122.4194),
            images=max_images
        )
        assert len(complaint_with_max_images.images) == 5
        
        # Test minimum audio duration
        short_audio = AudioUpload(
            filename="short_beep.wav",
            content_type="audio/wav",
            size_bytes=100000,
            duration_seconds=1.0,  # Exactly at minimum
            sample_rate=22050
        )
        
        complaint_with_short_audio = ComplaintCreate(
            citizen_id="short_audio_citizen",
            location=GPSCoordinates(latitude=37.7749, longitude=-122.4194),
            audio_file=short_audio
        )
        assert complaint_with_short_audio.audio_file.duration_seconds == 1.0


if __name__ == "__main__":
    pytest.main([__file__])