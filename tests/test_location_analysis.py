"""
Tests for location analysis functionality.
"""

import pytest
from datetime import datetime

from shared.geospatial import GeospatialAnalyzer, seed_sample_geospatial_data
from shared.models.geospatial import GPSCoordinates, AreaType, RiskLevel


class TestGeospatialAnalyzer:
    """Test the geospatial analyzer functionality."""
    
    @pytest.fixture(autouse=True)
    def setup_data(self):
        """Set up test data."""
        seed_sample_geospatial_data()
    
    def test_distance_calculation(self):
        """Test distance calculation between two points."""
        analyzer = GeospatialAnalyzer()
        
        # Test known distance (approximately 1 km)
        lat1, lon1 = 40.7589, -73.9851  # Point A
        lat2, lon2 = 40.7505, -73.9934  # Point B
        
        distance = analyzer.calculate_distance(lat1, lon1, lat2, lon2)
        
        # Should be approximately 1000 meters (allowing for some variance)
        assert 800 <= distance <= 1200
    
    def test_location_analysis_hospital_zone(self):
        """Test location analysis in hospital zone."""
        analyzer = GeospatialAnalyzer()
        
        # Coordinates near Central Hospital Zone
        coordinates = GPSCoordinates(latitude=40.7589, longitude=-73.9851)
        
        result = analyzer.analyze_location(coordinates, "test-complaint-1")
        
        assert result.complaint_id == "test-complaint-1"
        assert result.coordinates == coordinates
        assert result.area_type == AreaType.HOSPITAL_ZONE
        assert result.risk_level in [RiskLevel.MEDIUM, RiskLevel.HIGH]
        assert result.risk_score > 2.0
        assert len(result.sensitive_areas) > 0
        assert result.confidence > 0.7
        assert isinstance(result.analysis_timestamp, datetime)
    
    def test_location_analysis_residential(self):
        """Test location analysis in residential area."""
        analyzer = GeospatialAnalyzer()
        
        # Coordinates in residential area
        coordinates = GPSCoordinates(latitude=40.7282, longitude=-73.7949)
        
        result = analyzer.analyze_location(coordinates, "test-complaint-2")
        
        assert result.complaint_id == "test-complaint-2"
        assert result.area_type == AreaType.RESIDENTIAL
        assert result.risk_level in [RiskLevel.LOW, RiskLevel.MEDIUM]
        assert result.risk_score <= 5.0
        assert result.confidence > 0.5
    
    def test_location_analysis_unknown_area(self):
        """Test location analysis in unknown area."""
        analyzer = GeospatialAnalyzer()
        
        # Coordinates far from any known areas
        coordinates = GPSCoordinates(latitude=41.0000, longitude=-74.0000)
        
        result = analyzer.analyze_location(coordinates, "test-complaint-3")
        
        assert result.complaint_id == "test-complaint-3"
        assert result.area_type == AreaType.RESIDENTIAL  # Default
        assert result.risk_level == RiskLevel.LOW
        assert len(result.sensitive_areas) == 0
        assert len(result.critical_infrastructure) == 0
    
    def test_risk_level_determination(self):
        """Test risk level determination from scores."""
        analyzer = GeospatialAnalyzer()
        
        assert analyzer.determine_risk_level(2.0) == RiskLevel.LOW
        assert analyzer.determine_risk_level(5.0) == RiskLevel.MEDIUM
        assert analyzer.determine_risk_level(8.0) == RiskLevel.HIGH
        assert analyzer.determine_risk_level(10.0) == RiskLevel.HIGH
    
    def test_area_type_classification(self):
        """Test area type classification."""
        analyzer = GeospatialAnalyzer()
        
        # Hospital zone coordinates
        hospital_coords = GPSCoordinates(latitude=40.7589, longitude=-73.9851)
        assert analyzer.classify_area_type(hospital_coords) == AreaType.HOSPITAL_ZONE
        
        # School zone coordinates  
        school_coords = GPSCoordinates(latitude=40.7614, longitude=-73.9776)
        assert analyzer.classify_area_type(school_coords) == AreaType.SCHOOL_ZONE
        
        # Commercial area coordinates
        commercial_coords = GPSCoordinates(latitude=40.7505, longitude=-73.9934)
        assert analyzer.classify_area_type(commercial_coords) == AreaType.COMMERCIAL
    
    def test_population_density_calculation(self):
        """Test population density calculation."""
        analyzer = GeospatialAnalyzer()
        
        # High density area (hospital zone)
        high_density_coords = GPSCoordinates(latitude=40.7589, longitude=-73.9851)
        density = analyzer.calculate_population_density(high_density_coords)
        assert density > 1000
        
        # Lower density area (residential)
        low_density_coords = GPSCoordinates(latitude=40.7282, longitude=-73.7949)
        density = analyzer.calculate_population_density(low_density_coords)
        assert density <= 1000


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