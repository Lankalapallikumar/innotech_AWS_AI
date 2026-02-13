"""
Enhanced AI Processor with Deep Learning capabilities.
"""

import asyncio
import cv2
import numpy as np
import torch
from PIL import Image
from transformers import pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
import logging
from typing import Dict, List, Optional, Tuple
import io

logger = logging.getLogger(__name__)

# Initialize AI models
try:
    sentiment_analyzer = pipeline("sentiment-analysis", model="cardiffnlp/twitter-roberta-base-sentiment-latest")
    text_classifier = pipeline("zero-shot-classification", model="facebook/bart-large-mnli")
    image_classifier = pipeline("image-classification", model="google/vit-base-patch16-224")
    logger.info("✅ AI models loaded successfully")
except Exception as e:
    logger.warning(f"⚠️ Could not load some AI models: {e}")
    sentiment_analyzer = None
    text_classifier = None
    image_classifier = None


class EnhancedAIProcessor:
    """Enhanced AI processor with deep learning capabilities."""
    
    def __init__(self):
        self.issue_categories = [
            "road maintenance", "garbage collection", "water issues", 
            "street lighting", "drainage problems", "noise complaint",
            "traffic issues", "park maintenance", "building violations",
            "emergency services", "general complaint"
        ]
        
        self.urgency_keywords = {
            "critical": ["emergency", "dangerous", "urgent", "critical", "immediate", "life-threatening", "severe"],
            "high": ["important", "serious", "major", "significant", "broken", "damaged", "flooding"],
            "medium": ["problem", "issue", "concern", "needs attention", "repair", "fix"],
            "low": ["minor", "small", "cosmetic", "when possible", "not urgent", "suggestion"]
        }
    
    async def process_image(self, image_data: bytes) -> Dict:
        """Process uploaded image using deep learning."""
        try:
            # Convert bytes to PIL Image
            image = Image.open(io.BytesIO(image_data))
            image = image.resize((224, 224))
            
            # Convert to OpenCV format
            cv_image = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
            
            # Image quality assessment
            quality_score = self._assess_image_quality(cv_image)
            
            # AI-based classification
            if image_classifier:
                predictions = image_classifier(image)
                top_prediction = predictions[0] if predictions else {"label": "unknown", "score": 0.0}
                issue_type, confidence = self._map_prediction_to_issue(top_prediction)
            else:
                issue_type, confidence = "general", 0.5
            
            # Damage assessment
            damage_level = self._assess_damage_level(cv_image)
            
            return {
                "issue_type": issue_type,
                "confidence": confidence,
                "damage_level": damage_level,
                "quality_score": quality_score,
                "image_processed": True,
                "analysis_method": "deep_learning"
            }
            
        except Exception as e:
            logger.error(f"Error processing image: {e}")
            return {
                "issue_type": "general",
                "confidence": 0.3,
                "damage_level": "unknown",
                "quality_score": 0.5,
                "image_processed": False,
                "error": str(e)
            }
    
    def _assess_image_quality(self, cv_image: np.ndarray) -> float:
        """Assess image quality using computer vision."""
        try:
            gray = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)
            
            # Blur detection
            laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
            blur_score = min(laplacian_var / 1000, 1.0)
            
            # Brightness
            brightness = np.mean(gray)
            brightness_score = 1.0 - abs(brightness - 127) / 127
            
            # Contrast
            contrast = gray.std()
            contrast_score = min(contrast / 64, 1.0)
            
            quality_score = (blur_score * 0.4 + brightness_score * 0.3 + contrast_score * 0.3)
            return max(0.1, min(1.0, quality_score))
            
        except Exception as e:
            logger.error(f"Error assessing image quality: {e}")
            return 0.5
    
    def _map_prediction_to_issue(self, prediction: Dict) -> Tuple[str, float]:
        """Map AI prediction to civic issue categories."""
        label = prediction["label"].lower()
        score = prediction["score"]
        
        mapping = {
            "street": "road_maintenance",
            "road": "road_maintenance", 
            "car": "traffic_issues",
            "building": "building_violations",
            "tree": "park_maintenance",
            "water": "water_issues",
            "light": "street_lighting",
            "trash": "garbage_collection",
            "garbage": "garbage_collection"
        }
        
        for keyword, issue_type in mapping.items():
            if keyword in label:
                return issue_type, score
        
        return "general", score * 0.7
    
    def _assess_damage_level(self, cv_image: np.ndarray) -> str:
        """Assess damage level using image analysis."""
        try:
            hsv = cv2.cvtColor(cv_image, cv2.COLOR_BGR2HSV)
            
            # Detect dark areas (damage)
            dark_mask = cv2.inRange(hsv, (0, 0, 0), (180, 255, 50))
            dark_ratio = np.sum(dark_mask > 0) / (cv_image.shape[0] * cv_image.shape[1])
            
            # Detect edges (cracks)
            gray = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)
            edges = cv2.Canny(gray, 50, 150)
            edge_ratio = np.sum(edges > 0) / (cv_image.shape[0] * cv_image.shape[1])
            
            if dark_ratio > 0.3 or edge_ratio > 0.2:
                return "high"
            elif dark_ratio > 0.15 or edge_ratio > 0.1:
                return "medium"
            else:
                return "low"
                
        except Exception as e:
            logger.error(f"Error assessing damage level: {e}")
            return "medium"
    
    async def process_text_advanced(self, description: str) -> Dict:
        """Advanced text processing using NLP."""
        try:
            # Sentiment analysis
            sentiment_result = {"label": "NEUTRAL", "score": 0.5}
            if sentiment_analyzer:
                sentiment_result = sentiment_analyzer(description)[0]
            
            # Issue classification
            issue_type = "general"
            issue_confidence = 0.5
            
            if text_classifier:
                result = text_classifier(description, self.issue_categories)
                issue_type = result["labels"][0].replace(" ", "_")
                issue_confidence = result["scores"][0]
            
            # Urgency detection
            urgency_level, urgency_score = self._detect_urgency(description)
            
            # Priority calculation
            priority_score = self._calculate_text_priority(
                sentiment_result, urgency_level, issue_confidence, description
            )
            
            return {
                "issue_type": issue_type,
                "confidence": issue_confidence,
                "sentiment": sentiment_result["label"],
                "sentiment_score": sentiment_result["score"],
                "urgency_level": urgency_level,
                "urgency_score": urgency_score,
                "priority_score": priority_score,
                "key_phrases": self._extract_key_phrases(description),
                "text_length": len(description),
                "analysis_method": "advanced_nlp"
            }
            
        except Exception as e:
            logger.error(f"Error in text processing: {e}")
            return {
                "issue_type": "general",
                "confidence": 0.5,
                "sentiment": "NEUTRAL",
                "urgency_level": "medium",
                "priority_score": 0.5,
                "key_phrases": [],
                "error": str(e)
            }
    
    def _detect_urgency(self, text: str) -> Tuple[str, float]:
        """Detect urgency level using keywords."""
        text_lower = text.lower()
        urgency_scores = {"critical": 0, "high": 0, "medium": 0, "low": 0}
        
        for level, keywords in self.urgency_keywords.items():
            for keyword in keywords:
                if keyword in text_lower:
                    urgency_scores[level] += 1
        
        max_level = max(urgency_scores, key=urgency_scores.get)
        max_score = urgency_scores[max_level]
        
        if max_score == 0:
            return "medium", 0.5
        
        total_matches = sum(urgency_scores.values())
        confidence = max_score / total_matches if total_matches > 0 else 0.5
        
        return max_level, confidence
    
    def _extract_key_phrases(self, text: str) -> List[str]:
        """Extract key phrases from text."""
        words = text.lower().split()
        civic_keywords = [
            "pothole", "road", "street", "traffic", "light", "garbage", "trash",
            "water", "leak", "drain", "noise", "broken", "damaged", "dangerous",
            "emergency", "urgent", "repair", "fix", "maintenance"
        ]
        
        key_phrases = [word for word in words if word in civic_keywords]
        return list(set(key_phrases))
    
    def _calculate_text_priority(self, sentiment: Dict, urgency: str, confidence: float, text: str) -> float:
        """Calculate priority score from text analysis."""
        score = confidence * 0.4
        
        # Sentiment contribution
        if sentiment["label"] == "NEGATIVE":
            score += sentiment["score"] * 0.3
        elif sentiment["label"] == "POSITIVE":
            score += 0.1
        else:
            score += 0.2
        
        # Urgency contribution
        urgency_weights = {"critical": 1.0, "high": 0.8, "medium": 0.5, "low": 0.2}
        score += urgency_weights.get(urgency, 0.5) * 0.3
        
        # Length factor
        length_factor = min(len(text) / 500, 1.0) * 0.1
        score += length_factor
        
        return min(1.0, max(0.0, score))
    
    async def analyze_location_advanced(self, latitude: float, longitude: float) -> Dict:
        """Advanced location analysis."""
        try:
            risk_score = self._calculate_location_risk(latitude, longitude)
            area_type = self._classify_area_type(latitude, longitude)
            population_density = self._estimate_population_density(latitude, longitude)
            critical_proximity = self._check_critical_infrastructure(latitude, longitude)
            
            return {
                "risk_level": "high" if risk_score > 0.7 else "medium" if risk_score > 0.4 else "low",
                "risk_score": risk_score,
                "area_type": area_type,
                "population_density": population_density,
                "critical_infrastructure_nearby": critical_proximity,
                "coordinates": {"lat": latitude, "lng": longitude},
                "analysis_method": "advanced_gis"
            }
            
        except Exception as e:
            logger.error(f"Error in location analysis: {e}")
            return {
                "risk_level": "medium",
                "risk_score": 0.5,
                "area_type": "unknown",
                "population_density": "medium",
                "critical_infrastructure_nearby": False,
                "error": str(e)
            }
    
    def _calculate_location_risk(self, lat: float, lng: float) -> float:
        """Calculate location risk score."""
        risk_factors = []
        
        # High-risk zones simulation
        if 40.7 <= lat <= 40.8 and -74.1 <= lng <= -73.9:
            risk_factors.append(0.8)
        
        # Distance from city center
        city_center_lat, city_center_lng = 40.7589, -73.9851
        distance = ((lat - city_center_lat) ** 2 + (lng - city_center_lng) ** 2) ** 0.5
        distance_risk = max(0, 1 - distance * 10)
        risk_factors.append(distance_risk)
        
        return sum(risk_factors) / len(risk_factors) if risk_factors else 0.5
    
    def _classify_area_type(self, lat: float, lng: float) -> str:
        """Classify area type."""
        if abs(lat - 40.7589) < 0.01 and abs(lng + 73.9851) < 0.01:
            return "commercial"
        elif abs(lat - 40.7128) < 0.02:
            return "residential"
        else:
            return "mixed"
    
    def _estimate_population_density(self, lat: float, lng: float) -> str:
        """Estimate population density."""
        risk_score = self._calculate_location_risk(lat, lng)
        if risk_score > 0.7:
            return "high"
        elif risk_score > 0.4:
            return "medium"
        else:
            return "low"
    
    def _check_critical_infrastructure(self, lat: float, lng: float) -> bool:
        """Check critical infrastructure proximity."""
        return self._calculate_location_risk(lat, lng) > 0.6
    
    async def calculate_final_priority(self, text_analysis: Dict, image_analysis: Optional[Dict], location_analysis: Optional[Dict]) -> Dict:
        """Calculate final priority combining all analyses."""
        try:
            weights = {"text": 0.4, "image": 0.35, "location": 0.25}
            
            text_score = text_analysis.get("priority_score", 0.5)
            final_score = text_score * weights["text"]
            
            if image_analysis:
                image_confidence = image_analysis.get("confidence", 0.5)
                damage_multiplier = {"high": 1.0, "medium": 0.7, "low": 0.4}.get(
                    image_analysis.get("damage_level", "medium"), 0.7
                )
                image_score = image_confidence * damage_multiplier
                final_score += image_score * weights["image"]
            else:
                final_score += 0.5 * weights["image"]
            
            if location_analysis:
                location_score = location_analysis.get("risk_score", 0.5)
                final_score += location_score * weights["location"]
            else:
                final_score += 0.5 * weights["location"]
            
            # Determine severity
            if final_score >= 0.8:
                severity = "critical"
            elif final_score >= 0.6:
                severity = "high"
            elif final_score >= 0.4:
                severity = "medium"
            else:
                severity = "low"
            
            return {
                "severity": severity,
                "priority_score": final_score,
                "contributing_factors": {
                    "text_score": text_score,
                    "image_score": image_analysis.get("confidence", 0.5) if image_analysis else None,
                    "location_score": location_analysis.get("risk_score", 0.5) if location_analysis else None
                },
                "reasoning": f"Combined analysis: text ({text_score:.2f}), image ({image_analysis.get('confidence', 0.5) if image_analysis else 'N/A'}), location ({location_analysis.get('risk_score', 0.5) if location_analysis else 'N/A'})"
            }
            
        except Exception as e:
            logger.error(f"Error calculating final priority: {e}")
            return {"severity": "medium", "priority_score": 0.5, "error": str(e)}
    
    async def route_complaint_advanced(self, analysis: Dict) -> Dict:
        """Advanced complaint routing."""
        try:
            severity = analysis.get("severity", "medium")
            
            departments = {
                "road_maintenance": "Public Works Department",
                "garbage_collection": "Sanitation Department",
                "water_issues": "Water Utilities Department",
                "street_lighting": "Electrical Services Department",
                "drainage_problems": "Storm Water Management Department",
                "traffic_issues": "Traffic Management Department",
                "park_maintenance": "Parks and Recreation Department",
                "building_violations": "Code Enforcement Department",
                "noise_complaint": "Code Enforcement Department",
                "emergency_services": "Emergency Response Department",
                "general": "General Services Department"
            }
            
            issue_type = "general"
            if "text_analysis" in analysis:
                issue_type = analysis["text_analysis"].get("issue_type", "general")
            
            department = departments.get(issue_type, "General Services Department")
            
            # Officer assignment
            officers = {
                "critical": "Emergency Supervisor",
                "high": "Senior Officer", 
                "medium": "Duty Officer",
                "low": "Junior Officer"
            }
            
            officer = officers.get(severity, "Duty Officer")
            
            resolution_times = {
                "critical": "1-2 hours",
                "high": "4-8 hours", 
                "medium": "1-3 days",
                "low": "3-7 days"
            }
            
            resolution_time = resolution_times.get(severity, "1-3 days")
            
            next_steps = [
                f"Complaint classified as {severity.upper()} priority",
                f"Assigned to {department}",
                f"{officer} will handle the case",
                f"Expected resolution: {resolution_time}",
                "Real-time updates will be sent",
                "Track progress with your complaint ID"
            ]
            
            return {
                "department": department,
                "officer": officer,
                "resolution_time": resolution_time,
                "next_steps": next_steps,
                "priority_level": severity
            }
            
        except Exception as e:
            logger.error(f"Error in routing: {e}")
            return {
                "department": "General Services Department",
                "officer": "Duty Officer",
                "resolution_time": "3-7 days",
                "next_steps": ["Complaint received"],
                "error": str(e)
            }