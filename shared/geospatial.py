"""
Geospatial analysis utilities and database operations.
"""

import logging
import math
from datetime import datetime
from typing import List, Optional, Tuple

from sqlalchemy import and_, func, text
from sqlalchemy.orm import Session

from contextlib import contextmanager
from .database import SyncSessionLocal
from .models.geospatial import (
    AreaType, CriticalInfrastructure, GPSCoordinates, 
    LocationAnalysisResult, RiskLevel, GeospatialSensitiveArea
)

logger = logging.getLogger(__name__)


@contextmanager
def get_db_session():
    """Get database session as context manager."""
    db = SyncSessionLocal()
    try:
        yield db
    finally:
        db.close()


class GeospatialAnalyzer:
    """Handles geospatial analysis and database operations."""
    
    def __init__(self):
        self.earth_radius_km = 6371.0
    
    def calculate_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """
        Calculate the great circle distance between two points on Earth.
        Returns distance in meters.
        """
        # Convert latitude and longitude from degrees to radians
        lat1_rad = math.radians(lat1)
        lon1_rad = math.radians(lon1)
        lat2_rad = math.radians(lat2)
        lon2_rad = math.radians(lon2)
        
        # Haversine formula
        dlat = lat2_rad - lat1_rad
        dlon = lon2_rad - lon1_rad
        
        a = (math.sin(dlat / 2) ** 2 + 
             math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2) ** 2)
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        
        distance_km = self.earth_radius_km * c
        return distance_km * 1000  # Convert to meters
    
    def find_nearby_sensitive_areas(
        self, 
        coordinates: GPSCoordinates, 
        max_distance_meters: float = 1000
    ) -> List[Tuple[GeospatialSensitiveArea, float]]:
        """Find sensitive areas within specified distance."""
        with get_db_session() as db:
            areas = db.query(GeospatialSensitiveArea).filter(
                GeospatialSensitiveArea.is_active == True
            ).all()
            
            nearby_areas = []
            for area in areas:
                distance = self.calculate_distance(
                    coordinates.latitude, coordinates.longitude,
                    area.center_latitude, area.center_longitude
                )
                
                # Check if within area radius or max distance
                if distance <= max(area.radius_meters, max_distance_meters):
                    nearby_areas.append((area, distance))
            
            # Sort by distance
            nearby_areas.sort(key=lambda x: x[1])
            return nearby_areas
    
    def find_nearby_infrastructure(
        self, 
        coordinates: GPSCoordinates, 
        max_distance_meters: float = 2000
    ) -> List[Tuple[CriticalInfrastructure, float]]:
        """Find critical infrastructure within specified distance."""
        with get_db_session() as db:
            infrastructure = db.query(CriticalInfrastructure).filter(
                CriticalInfrastructure.is_active == True
            ).all()
            
            nearby_infrastructure = []
            for infra in infrastructure:
                distance = self.calculate_distance(
                    coordinates.latitude, coordinates.longitude,
                    infra.latitude, infra.longitude
                )
                
                # Check if within impact radius or max distance
                if distance <= max(infra.impact_radius_meters, max_distance_meters):
                    nearby_infrastructure.append((infra, distance))
            
            # Sort by distance
            nearby_infrastructure.sort(key=lambda x: x[1])
            return nearby_infrastructure
    
    def classify_area_type(self, coordinates: GPSCoordinates) -> AreaType:
        """Classify the area type based on nearby sensitive areas."""
        nearby_areas = self.find_nearby_sensitive_areas(coordinates, 500)
        
        if not nearby_areas:
            return AreaType.RESIDENTIAL  # Default
        
        # Priority order for area classification
        priority_types = [
            AreaType.HOSPITAL_ZONE,
            AreaType.SCHOOL_ZONE,
            AreaType.GOVERNMENT,
            AreaType.TRANSPORT_HUB,
            AreaType.COMMERCIAL,
            AreaType.INDUSTRIAL,
            AreaType.PARK,
            AreaType.RESIDENTIAL
        ]
        
        # Find the highest priority area type
        for priority_type in priority_types:
            for area, _ in nearby_areas:
                if area.area_type == priority_type.value:
                    return priority_type
        
        return AreaType.RESIDENTIAL
    
    def calculate_population_density(self, coordinates: GPSCoordinates) -> int:
        """Estimate population density based on nearby areas."""
        nearby_areas = self.find_nearby_sensitive_areas(coordinates, 1000)
        
        if not nearby_areas:
            return 100  # Default low density
        
        # Weight by distance and area size
        total_weighted_density = 0
        total_weight = 0
        
        for area, distance in nearby_areas:
            # Closer areas have more influence
            weight = max(0, 1000 - distance) / 1000
            total_weighted_density += area.population_density * weight
            total_weight += weight
        
        if total_weight == 0:
            return 100
        
        return int(total_weighted_density / total_weight)
    
    def calculate_risk_score(
        self, 
        coordinates: GPSCoordinates,
        area_type: AreaType,
        population_density: int,
        nearby_areas: List[Tuple[GeospatialSensitiveArea, float]],
        nearby_infrastructure: List[Tuple[CriticalInfrastructure, float]]
    ) -> Tuple[float, List[str]]:
        """Calculate risk score and identify risk factors."""
        base_score = 1.0
        risk_factors = []
        
        # Area type risk multiplier
        area_multipliers = {
            AreaType.HOSPITAL_ZONE: 2.5,
            AreaType.SCHOOL_ZONE: 2.0,
            AreaType.TRANSPORT_HUB: 1.8,
            AreaType.GOVERNMENT: 1.5,
            AreaType.COMMERCIAL: 1.3,
            AreaType.INDUSTRIAL: 1.2,
            AreaType.PARK: 0.8,
            AreaType.RESIDENTIAL: 1.0
        }
        
        area_multiplier = area_multipliers.get(area_type, 1.0)
        base_score *= area_multiplier
        
        if area_multiplier > 1.2:
            risk_factors.append(f"Located in {area_type.value.replace('_', ' ')} area")
        
        # Population density impact
        if population_density > 1000:
            density_multiplier = min(2.0, 1.0 + (population_density - 1000) / 2000)
            base_score *= density_multiplier
            risk_factors.append(f"High population density ({population_density} people/km²)")
        
        # Sensitive areas impact
        for area, distance in nearby_areas[:3]:  # Top 3 closest
            if distance < area.radius_meters:
                base_score *= area.risk_multiplier
                risk_factors.append(f"Within {area.name} ({int(distance)}m away)")
        
        # Critical infrastructure impact
        for infra, distance in nearby_infrastructure[:3]:  # Top 3 closest
            if distance < infra.impact_radius_meters:
                base_score *= infra.risk_multiplier
                risk_factors.append(f"Near {infra.name} ({int(distance)}m away)")
        
        # Cap the score at 10
        final_score = min(10.0, base_score)
        
        return final_score, risk_factors
    
    def determine_risk_level(self, risk_score: float) -> RiskLevel:
        """Determine risk level based on score."""
        if risk_score >= 7.0:
            return RiskLevel.HIGH
        elif risk_score >= 4.0:
            return RiskLevel.MEDIUM
        else:
            return RiskLevel.LOW
    
    def analyze_location(self, coordinates: GPSCoordinates, complaint_id: str) -> LocationAnalysisResult:
        """Perform complete location analysis."""
        try:
            # Find nearby areas and infrastructure
            nearby_areas = self.find_nearby_sensitive_areas(coordinates)
            nearby_infrastructure = self.find_nearby_infrastructure(coordinates)
            
            # Classify area and calculate population density
            area_type = self.classify_area_type(coordinates)
            population_density = self.calculate_population_density(coordinates)
            
            # Calculate risk score and factors
            risk_score, risk_factors = self.calculate_risk_score(
                coordinates, area_type, population_density, 
                nearby_areas, nearby_infrastructure
            )
            
            # Determine risk level
            risk_level = self.determine_risk_level(risk_score)
            
            # Extract names for response
            sensitive_area_names = [area.name for area, _ in nearby_areas[:5]]
            infrastructure_names = [infra.name for infra, _ in nearby_infrastructure[:5]]
            
            # Calculate confidence based on data availability
            confidence = 0.7  # Base confidence
            if nearby_areas:
                confidence += 0.15
            if nearby_infrastructure:
                confidence += 0.15
            confidence = min(1.0, confidence)
            
            return LocationAnalysisResult(
                complaint_id=complaint_id,
                coordinates=coordinates,
                risk_level=risk_level,
                area_type=area_type,
                population_density=population_density,
                sensitive_areas=sensitive_area_names,
                critical_infrastructure=infrastructure_names,
                risk_factors=risk_factors,
                risk_score=risk_score,
                confidence=confidence,
                analysis_timestamp=datetime.utcnow()
            )
            
        except Exception as e:
            logger.error(f"Error analyzing location for complaint {complaint_id}: {e}")
            # Return default low-risk analysis
            return LocationAnalysisResult(
                complaint_id=complaint_id,
                coordinates=coordinates,
                risk_level=RiskLevel.LOW,
                area_type=AreaType.RESIDENTIAL,
                population_density=100,
                sensitive_areas=[],
                critical_infrastructure=[],
                risk_factors=["Analysis failed - using default values"],
                risk_score=1.0,
                confidence=0.1,
                analysis_timestamp=datetime.utcnow()
            )


def seed_sample_geospatial_data():
    """Seed database with sample geospatial data."""
    with get_db_session() as db:
        # Check if data already exists
        if db.query(GeospatialSensitiveArea).count() > 0:
            logger.info("Geospatial data already exists, skipping seed")
            return
        
        # Sample sensitive areas
        sample_areas = [
            GeospatialSensitiveArea(
                name="Central Hospital Zone",
                area_type=AreaType.HOSPITAL_ZONE.value,
                center_latitude=40.7589,
                center_longitude=-73.9851,
                radius_meters=500,
                risk_multiplier=2.5,
                population_density=2000
            ),
            GeospatialSensitiveArea(
                name="Elementary School District",
                area_type=AreaType.SCHOOL_ZONE.value,
                center_latitude=40.7614,
                center_longitude=-73.9776,
                radius_meters=300,
                risk_multiplier=2.0,
                population_density=1500
            ),
            GeospatialSensitiveArea(
                name="Downtown Commercial",
                area_type=AreaType.COMMERCIAL.value,
                center_latitude=40.7505,
                center_longitude=-73.9934,
                radius_meters=1000,
                risk_multiplier=1.3,
                population_density=3000
            ),
            GeospatialSensitiveArea(
                name="Residential Neighborhood",
                area_type=AreaType.RESIDENTIAL.value,
                center_latitude=40.7282,
                center_longitude=-73.7949,
                radius_meters=800,
                risk_multiplier=1.0,
                population_density=800
            )
        ]
        
        # Sample critical infrastructure
        sample_infrastructure = [
            CriticalInfrastructure(
                name="City General Hospital",
                infrastructure_type="hospital",
                latitude=40.7589,
                longitude=-73.9851,
                impact_radius_meters=400,
                risk_multiplier=2.0
            ),
            CriticalInfrastructure(
                name="Main Fire Station",
                infrastructure_type="fire_station",
                latitude=40.7505,
                longitude=-73.9934,
                impact_radius_meters=600,
                risk_multiplier=1.5
            ),
            CriticalInfrastructure(
                name="Central Bridge",
                infrastructure_type="bridge",
                latitude=40.7061,
                longitude=-74.0087,
                impact_radius_meters=800,
                risk_multiplier=1.8
            ),
            CriticalInfrastructure(
                name="Main Street Elementary",
                infrastructure_type="school",
                latitude=40.7614,
                longitude=-73.9776,
                impact_radius_meters=300,
                risk_multiplier=2.0
            )
        ]
        
        # Add to database
        for area in sample_areas:
            db.add(area)
        
        for infra in sample_infrastructure:
            db.add(infra)
        
        db.commit()
        logger.info(f"Seeded {len(sample_areas)} sensitive areas and {len(sample_infrastructure)} infrastructure items")


# Global analyzer instance
geospatial_analyzer = GeospatialAnalyzer()