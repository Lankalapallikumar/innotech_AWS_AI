"""
Validation utilities for the Urban Civic Issue Prioritization System.
"""

import mimetypes
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

try:
    import magic
    MAGIC_AVAILABLE = True
except ImportError:
    MAGIC_AVAILABLE = False

try:
    import librosa
    import numpy as np
    LIBROSA_AVAILABLE = True
except ImportError:
    LIBROSA_AVAILABLE = False

from .models.complaint import (
    FileType,
    FileUpload,
    ImageUpload,
    AudioUpload,
    FileValidationResult,
    ComplaintValidationError,
)


class FileValidator:
    """Comprehensive file validation utility."""
    
    # MIME type mappings for security
    SECURE_IMAGE_TYPES = {
        'image/jpeg': ['.jpg', '.jpeg'],
        'image/png': ['.png'],
        'image/webp': ['.webp'],
    }
    
    SECURE_AUDIO_TYPES = {
        'audio/mpeg': ['.mp3'],
        'audio/wav': ['.wav'],
        'audio/mp4': ['.m4a'],
        'audio/ogg': ['.ogg'],
        'audio/webm': ['.webm'],
    }
    
    @classmethod
    def validate_file_content(cls, file_path: str, expected_type: str) -> Tuple[bool, List[str]]:
        """
        Validate file content matches expected type using magic numbers.
        
        Args:
            file_path: Path to the file to validate
            expected_type: Expected MIME type
            
        Returns:
            Tuple of (is_valid, error_messages)
        """
        errors = []
        
        if not MAGIC_AVAILABLE:
            errors.append("File content validation not available - python-magic not installed")
            return False, errors
        
        try:
            # Use python-magic to detect actual file type
            detected_type = magic.from_file(file_path, mime=True)
            
            # Check if detected type matches expected
            if detected_type != expected_type:
                # Allow some common variations
                if expected_type == 'image/jpeg' and detected_type in ['image/jpg']:
                    pass  # Accept jpg as jpeg
                elif expected_type == 'audio/mpeg' and detected_type in ['audio/mp3']:
                    pass  # Accept mp3 as mpeg
                else:
                    errors.append(f"File content type {detected_type} doesn't match expected {expected_type}")
            
            return len(errors) == 0, errors
            
        except Exception as e:
            errors.append(f"Failed to validate file content: {str(e)}")
            return False, errors
    
    @classmethod
    def validate_image_file(cls, file_path: str, max_size_mb: int = 10) -> FileValidationResult:
        """
        Comprehensive image file validation.
        
        Args:
            file_path: Path to image file
            max_size_mb: Maximum file size in MB
            
        Returns:
            FileValidationResult with validation details
        """
        filename = Path(file_path).name
        errors = []
        warnings = []
        detected_type = None
        
        try:
            # Check file exists and size
            file_size = Path(file_path).stat().st_size
            file_size_mb = file_size / (1024 * 1024)
            
            if file_size_mb > max_size_mb:
                errors.append(f"File size {file_size_mb:.1f}MB exceeds maximum {max_size_mb}MB")
            
            # Detect MIME type if magic is available
            if MAGIC_AVAILABLE:
                try:
                    detected_type = magic.from_file(file_path, mime=True)
                    
                    # Validate it's a supported image type
                    if detected_type not in cls.SECURE_IMAGE_TYPES:
                        errors.append(f"Unsupported image type: {detected_type}")
                except Exception as e:
                    warnings.append(f"Could not detect file type: {str(e)}")
            else:
                # Fallback to extension-based detection
                ext = Path(file_path).suffix.lower()
                if ext in ['.jpg', '.jpeg']:
                    detected_type = 'image/jpeg'
                elif ext == '.png':
                    detected_type = 'image/png'
                elif ext == '.webp':
                    detected_type = 'image/webp'
                else:
                    errors.append(f"Unsupported image extension: {ext}")
            
            # Use PIL to validate image integrity and get dimensions if available
            if PIL_AVAILABLE and len(errors) == 0:
                try:
                    with Image.open(file_path) as img:
                        width, height = img.size
                        
                        # Check minimum dimensions
                        if width < 100 or height < 100:
                            errors.append(f"Image resolution {width}x{height} too low (minimum 100x100)")
                        
                        # Check maximum dimensions
                        if width > 8000 or height > 8000:
                            errors.append(f"Image resolution {width}x{height} too high (maximum 8000x8000)")
                        
                        # Check aspect ratio
                        aspect_ratio = max(width, height) / min(width, height)
                        if aspect_ratio > 10:
                            warnings.append(f"Unusual aspect ratio {aspect_ratio:.1f}:1")
                        
                        # Check for potential issues
                        if img.mode not in ['RGB', 'RGBA', 'L']:
                            warnings.append(f"Unusual color mode: {img.mode}")
                        
                        # Verify image can be processed
                        img.verify()
                        
                except Exception as e:
                    errors.append(f"Image validation failed: {str(e)}")
            elif not PIL_AVAILABLE:
                warnings.append("Advanced image validation not available - PIL not installed")
            
            return FileValidationResult(
                filename=filename,
                valid=len(errors) == 0,
                errors=errors,
                warnings=warnings,
                detected_type=detected_type,
                file_size_mb=file_size_mb
            )
            
        except Exception as e:
            return FileValidationResult(
                filename=filename,
                valid=False,
                errors=[f"File validation error: {str(e)}"],
                detected_type=None,
                file_size_mb=None
            )
    
    @classmethod
    def validate_audio_file(cls, file_path: str, max_size_mb: int = 50) -> FileValidationResult:
        """
        Comprehensive audio file validation.
        
        Args:
            file_path: Path to audio file
            max_size_mb: Maximum file size in MB
            
        Returns:
            FileValidationResult with validation details
        """
        filename = Path(file_path).name
        errors = []
        warnings = []
        detected_type = None
        
        try:
            # Check file exists and size
            file_size = Path(file_path).stat().st_size
            file_size_mb = file_size / (1024 * 1024)
            
            if file_size_mb > max_size_mb:
                errors.append(f"File size {file_size_mb:.1f}MB exceeds maximum {max_size_mb}MB")
            
            # Detect MIME type if magic is available
            if MAGIC_AVAILABLE:
                try:
                    detected_type = magic.from_file(file_path, mime=True)
                    
                    # Validate it's a supported audio type
                    if detected_type not in cls.SECURE_AUDIO_TYPES:
                        errors.append(f"Unsupported audio type: {detected_type}")
                except Exception as e:
                    warnings.append(f"Could not detect file type: {str(e)}")
            else:
                # Fallback to extension-based detection
                ext = Path(file_path).suffix.lower()
                if ext == '.mp3':
                    detected_type = 'audio/mpeg'
                elif ext == '.wav':
                    detected_type = 'audio/wav'
                elif ext == '.m4a':
                    detected_type = 'audio/mp4'
                elif ext == '.ogg':
                    detected_type = 'audio/ogg'
                elif ext == '.webm':
                    detected_type = 'audio/webm'
                else:
                    errors.append(f"Unsupported audio extension: {ext}")
            
            # Use librosa to validate audio integrity and get properties if available
            if LIBROSA_AVAILABLE and len(errors) == 0:
                try:
                    # Load audio file
                    y, sr = librosa.load(file_path, sr=None)
                    duration = len(y) / sr
                    
                    # Check duration limits
                    if duration < 1:
                        errors.append(f"Audio duration {duration:.1f}s too short (minimum 1s)")
                    elif duration > 300:  # 5 minutes
                        errors.append(f"Audio duration {duration:.1f}s too long (maximum 300s)")
                    
                    # Check sample rate
                    if sr < 8000:
                        errors.append(f"Sample rate {sr}Hz too low (minimum 8kHz)")
                    elif sr > 48000:
                        warnings.append(f"High sample rate {sr}Hz may not be necessary")
                    
                    # Check for silence (might indicate corrupted file)
                    if np.max(np.abs(y)) < 0.001:
                        warnings.append("Audio appears to be very quiet or silent")
                    
                    # Check for clipping
                    if np.max(np.abs(y)) > 0.99:
                        warnings.append("Audio may be clipped (distorted)")
                    
                except Exception as e:
                    errors.append(f"Audio validation failed: {str(e)}")
            elif not LIBROSA_AVAILABLE:
                warnings.append("Advanced audio validation not available - librosa not installed")
            
            return FileValidationResult(
                filename=filename,
                valid=len(errors) == 0,
                errors=errors,
                warnings=warnings,
                detected_type=detected_type,
                file_size_mb=file_size_mb
            )
            
        except Exception as e:
            return FileValidationResult(
                filename=filename,
                valid=False,
                errors=[f"File validation error: {str(e)}"],
                detected_type=None,
                file_size_mb=None
            )


class GPSValidator:
    """GPS coordinate validation utilities."""
    
    # Known problematic coordinate ranges
    NULL_ISLAND_RADIUS = 0.001  # Degrees around 0,0
    POLAR_THRESHOLD = 85  # Degrees latitude for polar regions
    
    @classmethod
    def validate_coordinates(cls, latitude: float, longitude: float) -> Tuple[bool, List[str]]:
        """
        Validate GPS coordinates for reasonableness.
        
        Args:
            latitude: Latitude in decimal degrees
            longitude: Longitude in decimal degrees
            
        Returns:
            Tuple of (is_valid, error_messages)
        """
        errors = []
        
        # Basic range validation
        if not (-90 <= latitude <= 90):
            errors.append(f"Latitude {latitude} out of valid range (-90 to 90)")
        
        if not (-180 <= longitude <= 180):
            errors.append(f"Longitude {longitude} out of valid range (-180 to 180)")
        
        # Check for null island (0,0) which is often invalid
        if abs(latitude) < cls.NULL_ISLAND_RADIUS and abs(longitude) < cls.NULL_ISLAND_RADIUS:
            errors.append("Coordinates too close to null island (0,0) - likely invalid")
        
        # Check for polar regions (unusual for civic complaints)
        if abs(latitude) > cls.POLAR_THRESHOLD:
            errors.append(f"Coordinates in polar region (latitude {latitude}) - please verify")
        
        # Check for obviously swapped coordinates
        if abs(latitude) > abs(longitude) and abs(longitude) < 90 and abs(latitude) < 180:
            # This might indicate swapped lat/lon, but don't fail validation
            pass
        
        # Check for identical lat/lon (suspicious unless near equator/prime meridian)
        if latitude == longitude and abs(latitude) > 0.1:
            errors.append("Latitude and longitude are identical - please verify")
        
        return len(errors) == 0, errors
    
    @classmethod
    def validate_accuracy(cls, accuracy: Optional[float]) -> Tuple[bool, List[str]]:
        """
        Validate GPS accuracy value.
        
        Args:
            accuracy: GPS accuracy in meters
            
        Returns:
            Tuple of (is_valid, error_messages)
        """
        errors = []
        
        if accuracy is not None:
            if accuracy < 0:
                errors.append("GPS accuracy cannot be negative")
            elif accuracy > 1000:
                errors.append(f"GPS accuracy {accuracy}m seems too low - please try again in better location")
        
        return len(errors) == 0, errors


class ContentValidator:
    """Content validation utilities."""
    
    # Spam detection patterns
    SPAM_PATTERNS = [
        r'(.)\1{10,}',  # Repeated characters
        r'\b(\w+)\s+\1\s+\1\b',  # Repeated words
        r'^[^a-zA-Z]*$',  # No letters (only symbols/numbers)
    ]
    
    @classmethod
    def validate_text_content(cls, text: str, min_length: int = 10, max_length: int = 2000) -> Tuple[bool, List[str]]:
        """
        Validate text content for spam and quality.
        
        Args:
            text: Text to validate
            min_length: Minimum meaningful length
            max_length: Maximum allowed length
            
        Returns:
            Tuple of (is_valid, error_messages)
        """
        errors = []
        
        if not text or len(text.strip()) == 0:
            return True, []  # Empty text is allowed
        
        clean_text = text.strip()
        
        # Length validation
        if len(clean_text) < min_length:
            errors.append(f"Text too short - please provide at least {min_length} characters")
        
        if len(clean_text) > max_length:
            errors.append(f"Text too long - maximum {max_length} characters allowed")
        
        # Spam detection
        for pattern in cls.SPAM_PATTERNS:
            if re.search(pattern, clean_text, re.IGNORECASE):
                errors.append("Text appears to contain spam or repeated content")
                break
        
        # Character diversity check (avoid keyboard mashing)
        unique_chars = len(set(clean_text.lower()))
        total_chars = len(clean_text)
        
        if total_chars > 20 and unique_chars < total_chars / 10:
            errors.append("Text appears to contain repeated or random characters")
        
        return len(errors) == 0, errors
    
    @classmethod
    def validate_contact_info(cls, phone: Optional[str], email: Optional[str]) -> Tuple[bool, List[str]]:
        """
        Validate contact information.
        
        Args:
            phone: Phone number
            email: Email address
            
        Returns:
            Tuple of (is_valid, error_messages)
        """
        errors = []
        
        # Phone validation
        if phone:
            clean_phone = re.sub(r'[\s\-\(\)\+]', '', phone)
            if not clean_phone.isdigit():
                errors.append("Phone number must contain only digits and formatting characters")
            elif len(clean_phone) < 7 or len(clean_phone) > 15:
                errors.append("Phone number length invalid (must be 7-15 digits)")
        
        # Email validation
        if email:
            email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
            if not re.match(email_pattern, email):
                errors.append("Invalid email format")
            elif len(email) > 255:
                errors.append("Email address too long")
        
        return len(errors) == 0, errors


def create_validation_error(field: str, message: str, code: str, value: Optional[str] = None) -> ComplaintValidationError:
    """
    Create a standardized validation error.
    
    Args:
        field: Field name that failed validation
        message: Human-readable error message
        code: Error code for programmatic handling
        value: The invalid value (if safe to include)
        
    Returns:
        ComplaintValidationError object
    """
    return ComplaintValidationError(
        field=field,
        message=message,
        code=code,
        value=value
    )