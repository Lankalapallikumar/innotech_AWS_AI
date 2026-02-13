"""
Simple tests for location analysis functionality.
"""

import pytest
from shared.models.geospatial import GPSCoordinates, AreaType, RiskLevel


def test_gps_coordinates_validation():
    """Test GPS coordinates validation."""
    # Valid coordinates
    valid_coords = GPSCoordinates(latitude=40.7589, longitude=-73.9851)
    assert valid_coords.latitude == 40.7589
    assert valid_coords.longitude == -73.9851
    
    # Test with accuracy
    coords_with_accuracy = GPSCoordinates(
        latitude=40.7589, 
        longitude=-73.9851, 
        accuracy=10.5
    )
    assert coords_with_accuracy.accuracy == 10.5
    
    # Invalid coordinates should raise validation error
    with pytest.raises(ValueError):
        GPSCoordinates(latitude=91.0, longitude=-73.9851)  # Invalid latitude
    
    with pytest.raises(ValueError):
        GPSCoordinates(latitude=40.7589, longitude=181.0)  # Invalid longitude
    
    with pytest.raises(ValueError):
        GPSCoordinates(latitude=40.7589, longitude=-73.9851, accuracy=-1)  # Invalid accuracy


def test_area_type_enum():
    """Test area type enumeration."""
    assert AreaType.RESIDENTIAL == "residential"
    assert AreaType.HOSPITAL_ZONE == "hospital_zone"
    assert AreaType.SCHOOL_ZONE == "school_zone"
    assert AreaType.COMMERCIAL == "commercial"


def test_risk_level_enum():
    """Test risk level enumeration."""
    assert RiskLevel.LOW == "low"
    assert RiskLevel.MEDIUM == "medium"
    assert RiskLevel.HIGH == "high"