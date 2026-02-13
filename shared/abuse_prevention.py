"""
Abuse prevention system for the Urban Civic Issue Prioritization System.
Detects and prevents abuse of the complaint system.
"""

import hashlib
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

from .audit import audit_logger
from .config import get_settings
from .models.audit import ActorType, AuditAction
from .redis_client import get_redis_client

logger = logging.getLogger(__name__)
settings = get_settings()
redis_client = get_redis_client()


class AbuseDetector:
    """Detects various forms of abuse in the complaint system."""
    
    def __init__(self):
        # Detection thresholds
        self.max_complaints_per_hour = 5
        self.max_complaints_per_day = 20
        self.duplicate_threshold = 0.85  # Similarity threshold for duplicate detection
        self.false_complaint_threshold = 3  # Number of false complaints before flagging
        
        # Time windows for analysis
        self.short_window = timedelta(hours=1)
        self.medium_window = timedelta(hours=24)
        self.long_window = timedelta(days=7)
        
        # Redis keys for tracking
        self.rate_limit_key = "abuse:rate_limit"
        self.duplicate_key = "abuse:duplicates"
        self.false_complaint_key = "abuse:false_complaints"
        self.suspicious_patterns_key = "abuse:patterns"
    
    async def analyze_complaint_for_abuse(self, complaint_data: Dict) -> Dict:
        """Comprehensive abuse analysis for a new complaint."""
        try:
            logger.info(f"Analyzing complaint {complaint_data.get('complaint_id')} for abuse patterns")
            
            abuse_indicators = {
                "rate_limiting": await self._check_rate_limiting(complaint_data),
                "duplicate_detection": await self._check_for_duplicates(complaint_data),
                "pattern_analysis": await self._analyze_suspicious_patterns(complaint_data),
                "content_analysis": self._analyze_complaint_content(complaint_data),
                "location_analysis": await self._analyze_location_patterns(complaint_data)
            }
            
            # Calculate overall abuse score
            abuse_score = self._calculate_abuse_score(abuse_indicators)
            
            # Determine if complaint should be flagged
            should_flag = abuse_score > 0.7
            requires_verification = abuse_score > 0.5
            
            result = {
                "abuse_score": abuse_score,
                "flagged_for_review": should_flag,
                "requires_verification": requires_verification,
                "indicators": abuse_indicators,
                "recommended_action": self._get_recommended_action(abuse_score, abuse_indicators)
            }
            
            # Log abuse analysis
            if should_flag or requires_verification:
                audit_logger.log_entry(
                    complaint_id=complaint_data.get("complaint_id", "unknown"),
                    action=AuditAction.ABUSE_DETECTED,
                    actor=ActorType.SYSTEM,
                    actor_id="abuse-detector",
                    details={
                        "abuse_score": abuse_score,
                        "flagged": should_flag,
                        "verification_required": requires_verification,
                        "primary_indicators": [k for k, v in abuse_indicators.items() if v.get("flagged", False)]
                    },
                    reasoning=f"Abuse analysis completed: score {abuse_score:.2f}"
                )
            
            return result
            
        except Exception as e:
            logger.error(f"Error analyzing complaint for abuse: {e}")
            return {
                "abuse_score": 0.0,
                "flagged_for_review": False,
                "requires_verification": False,
                "error": str(e)
            }
    
    async def _check_rate_limiting(self, complaint_data: Dict) -> Dict:
        """Check for rate limiting violations."""
        try:
            submitter_id = self._get_submitter_identifier(complaint_data)
            current_time = datetime.utcnow()
            
            # Check hourly rate
            hourly_key = f"{self.rate_limit_key}:hourly:{submitter_id}:{current_time.strftime('%Y%m%d%H')}"
            hourly_count = await redis_client.incr_async(hourly_key)
            await redis_client.expire_async(hourly_key, 3600)  # 1 hour expiry
            
            # Check daily rate
            daily_key = f"{self.rate_limit_key}:daily:{submitter_id}:{current_time.strftime('%Y%m%d')}"
            daily_count = await redis_client.incr_async(daily_key)
            await redis_client.expire_async(daily_key, 86400)  # 24 hour expiry
            
            hourly_exceeded = hourly_count > self.max_complaints_per_hour
            daily_exceeded = daily_count > self.max_complaints_per_day
            
            return {
                "flagged": hourly_exceeded or daily_exceeded,
                "hourly_count": hourly_count,
                "daily_count": daily_count,
                "hourly_limit_exceeded": hourly_exceeded,
                "daily_limit_exceeded": daily_exceeded,
                "severity": "high" if hourly_exceeded else ("medium" if daily_exceeded else "low")
            }
            
        except Exception as e:
            logger.error(f"Error checking rate limits: {e}")
            return {"flagged": False, "error": str(e)}
    
    async def _check_for_duplicates(self, complaint_data: Dict) -> Dict:
        """Check for duplicate or near-duplicate complaints."""
        try:
            complaint_hash = self._generate_complaint_hash(complaint_data)
            submitter_id = self._get_submitter_identifier(complaint_data)
            
            # Check for exact duplicates
            duplicate_key = f"{self.duplicate_key}:{submitter_id}:{complaint_hash}"
            is_exact_duplicate = await redis_client.exists_async(duplicate_key)
            
            if not is_exact_duplicate:
                # Store this complaint hash
                await redis_client.setex_async(duplicate_key, 86400, "1")  # 24 hour expiry
            
            # Check for similar complaints (simplified similarity check)
            similar_complaints = await self._find_similar_complaints(complaint_data, submitter_id)
            
            return {
                "flagged": is_exact_duplicate or len(similar_complaints) > 2,
                "exact_duplicate": bool(is_exact_duplicate),
                "similar_count": len(similar_complaints),
                "similarity_threshold": self.duplicate_threshold,
                "severity": "high" if is_exact_duplicate else ("medium" if len(similar_complaints) > 2 else "low")
            }
            
        except Exception as e:
            logger.error(f"Error checking for duplicates: {e}")
            return {"flagged": False, "error": str(e)}
    
    async def _analyze_suspicious_patterns(self, complaint_data: Dict) -> Dict:
        """Analyze for suspicious behavioral patterns."""
        try:
            submitter_id = self._get_submitter_identifier(complaint_data)
            
            # Check submission time patterns
            time_pattern_suspicious = self._check_time_patterns(complaint_data)
            
            # Check location patterns
            location_pattern_suspicious = await self._check_location_clustering(complaint_data, submitter_id)
            
            # Check content patterns
            content_pattern_suspicious = self._check_content_patterns(complaint_data)
            
            suspicious_indicators = []
            if time_pattern_suspicious:
                suspicious_indicators.append("unusual_timing")
            if location_pattern_suspicious:
                suspicious_indicators.append("location_clustering")
            if content_pattern_suspicious:
                suspicious_indicators.append("content_patterns")
            
            return {
                "flagged": len(suspicious_indicators) >= 2,
                "indicators": suspicious_indicators,
                "time_pattern_suspicious": time_pattern_suspicious,
                "location_pattern_suspicious": location_pattern_suspicious,
                "content_pattern_suspicious": content_pattern_suspicious,
                "severity": "high" if len(suspicious_indicators) >= 2 else "low"
            }
            
        except Exception as e:
            logger.error(f"Error analyzing suspicious patterns: {e}")
            return {"flagged": False, "error": str(e)}
    
    def _analyze_complaint_content(self, complaint_data: Dict) -> Dict:
        """Analyze complaint content for abuse indicators."""
        try:
            description = complaint_data.get("description", "").lower()
            
            # Check for spam indicators
            spam_keywords = ["test", "testing", "spam", "fake", "dummy"]
            spam_score = sum(1 for keyword in spam_keywords if keyword in description)
            
            # Check for inappropriate content
            inappropriate_keywords = ["hate", "revenge", "false", "lie"]
            inappropriate_score = sum(1 for keyword in inappropriate_keywords if keyword in description)
            
            # Check description length (too short might be spam)
            too_short = len(description.strip()) < 10
            
            # Check for repeated characters or words
            has_repetition = self._check_text_repetition(description)
            
            content_flags = []
            if spam_score > 0:
                content_flags.append("spam_keywords")
            if inappropriate_score > 0:
                content_flags.append("inappropriate_content")
            if too_short:
                content_flags.append("too_short")
            if has_repetition:
                content_flags.append("repetitive_text")
            
            return {
                "flagged": len(content_flags) >= 2,
                "flags": content_flags,
                "spam_score": spam_score,
                "inappropriate_score": inappropriate_score,
                "description_length": len(description),
                "severity": "medium" if len(content_flags) >= 2 else "low"
            }
            
        except Exception as e:
            logger.error(f"Error analyzing complaint content: {e}")
            return {"flagged": False, "error": str(e)}
    
    async def _analyze_location_patterns(self, complaint_data: Dict) -> Dict:
        """Analyze location-based abuse patterns."""
        try:
            latitude = complaint_data.get("latitude")
            longitude = complaint_data.get("longitude")
            
            if not latitude or not longitude:
                return {"flagged": False, "reason": "no_location_data"}
            
            submitter_id = self._get_submitter_identifier(complaint_data)
            
            # Check for location clustering (multiple complaints from exact same location)
            location_key = f"location:{submitter_id}:{latitude}:{longitude}"
            location_count = await redis_client.incr_async(location_key)
            await redis_client.expire_async(location_key, 86400)  # 24 hour expiry
            
            # Check for impossible location changes (too fast travel)
            impossible_travel = await self._check_impossible_travel(complaint_data, submitter_id)
            
            return {
                "flagged": location_count > 3 or impossible_travel,
                "same_location_count": location_count,
                "impossible_travel": impossible_travel,
                "severity": "high" if impossible_travel else ("medium" if location_count > 3 else "low")
            }
            
        except Exception as e:
            logger.error(f"Error analyzing location patterns: {e}")
            return {"flagged": False, "error": str(e)}
    
    def _calculate_abuse_score(self, indicators: Dict) -> float:
        """Calculate overall abuse score from indicators."""
        weights = {
            "rate_limiting": 0.3,
            "duplicate_detection": 0.25,
            "pattern_analysis": 0.2,
            "content_analysis": 0.15,
            "location_analysis": 0.1
        }
        
        score = 0.0
        
        for indicator_type, weight in weights.items():
            indicator = indicators.get(indicator_type, {})
            if indicator.get("flagged", False):
                severity = indicator.get("severity", "low")
                severity_multiplier = {"low": 0.3, "medium": 0.6, "high": 1.0}.get(severity, 0.3)
                score += weight * severity_multiplier
        
        return min(score, 1.0)  # Cap at 1.0
    
    def _get_recommended_action(self, abuse_score: float, indicators: Dict) -> str:
        """Get recommended action based on abuse analysis."""
        if abuse_score > 0.8:
            return "block_and_review"
        elif abuse_score > 0.6:
            return "require_verification"
        elif abuse_score > 0.4:
            return "flag_for_monitoring"
        else:
            return "process_normally"
    
    def _get_submitter_identifier(self, complaint_data: Dict) -> str:
        """Get a consistent identifier for the complaint submitter."""
        # Use IP address, phone number, or email as identifier
        ip_address = complaint_data.get("ip_address", "unknown")
        phone = complaint_data.get("phone_number", "")
        email = complaint_data.get("email", "")
        
        # Create a hash of available identifiers
        identifier_string = f"{ip_address}:{phone}:{email}"
        return hashlib.md5(identifier_string.encode()).hexdigest()[:16]
    
    def _generate_complaint_hash(self, complaint_data: Dict) -> str:
        """Generate a hash for duplicate detection."""
        # Use description, location, and issue type for hash
        description = complaint_data.get("description", "").lower().strip()
        latitude = str(complaint_data.get("latitude", ""))
        longitude = str(complaint_data.get("longitude", ""))
        issue_type = complaint_data.get("issue_type", "")
        
        hash_string = f"{description}:{latitude}:{longitude}:{issue_type}"
        return hashlib.md5(hash_string.encode()).hexdigest()
    
    async def _find_similar_complaints(self, complaint_data: Dict, submitter_id: str) -> List[str]:
        """Find similar complaints from the same submitter (simplified implementation)."""
        # In a real implementation, this would use more sophisticated similarity matching
        # For now, return empty list as placeholder
        return []
    
    def _check_time_patterns(self, complaint_data: Dict) -> bool:
        """Check for suspicious timing patterns."""
        # Check if complaint is submitted at unusual hours (e.g., 2-5 AM)
        timestamp = complaint_data.get("timestamp")
        if timestamp:
            try:
                dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                hour = dt.hour
                return 2 <= hour <= 5  # Suspicious if submitted between 2-5 AM
            except:
                pass
        return False
    
    async def _check_location_clustering(self, complaint_data: Dict, submitter_id: str) -> bool:
        """Check for suspicious location clustering."""
        # Simplified check - in reality would analyze geographic clustering
        latitude = complaint_data.get("latitude")
        longitude = complaint_data.get("longitude")
        
        if not latitude or not longitude:
            return False
        
        # Check if submitter has complaints in widely different locations in short time
        location_history_key = f"location_history:{submitter_id}"
        # This would store and analyze location history
        return False  # Placeholder
    
    def _check_content_patterns(self, complaint_data: Dict) -> bool:
        """Check for suspicious content patterns."""
        description = complaint_data.get("description", "")
        
        # Check for template-like content
        template_indicators = [
            "this is a test",
            "testing the system",
            "sample complaint",
            "lorem ipsum"
        ]
        
        return any(indicator in description.lower() for indicator in template_indicators)
    
    def _check_text_repetition(self, text: str) -> bool:
        """Check for repetitive text patterns."""
        words = text.split()
        if len(words) < 3:
            return False
        
        # Check for repeated words
        word_counts = {}
        for word in words:
            word_counts[word] = word_counts.get(word, 0) + 1
        
        # Flag if any word appears more than 30% of the time
        max_count = max(word_counts.values())
        return max_count > len(words) * 0.3
    
    async def _check_impossible_travel(self, complaint_data: Dict, submitter_id: str) -> bool:
        """Check for impossible travel between complaint locations."""
        # This would check if the submitter could physically travel between
        # complaint locations in the time between submissions
        # Placeholder implementation
        return False


class VerificationHandler:
    """Handles additional verification for flagged complaints."""
    
    def __init__(self):
        self.verification_queue_key = "verification_queue"
        self.verification_timeout = 3600  # 1 hour
    
    async def require_additional_verification(self, complaint_data: Dict, abuse_analysis: Dict) -> Dict:
        """Require additional verification for suspicious complaints."""
        try:
            complaint_id = complaint_data.get("complaint_id")
            logger.info(f"Requiring additional verification for complaint {complaint_id}")
            
            verification_request = {
                "complaint_id": complaint_id,
                "timestamp": datetime.utcnow().isoformat(),
                "abuse_score": abuse_analysis.get("abuse_score", 0.0),
                "verification_type": self._determine_verification_type(abuse_analysis),
                "status": "pending",
                "expires_at": (datetime.utcnow() + timedelta(seconds=self.verification_timeout)).isoformat()
            }
            
            # Add to verification queue
            await redis_client.lpush_async(
                self.verification_queue_key,
                json.dumps(verification_request)
            )
            
            # Log verification requirement
            audit_logger.log_entry(
                complaint_id=complaint_id,
                action=AuditAction.VERIFICATION_REQUIRED,
                actor=ActorType.SYSTEM,
                actor_id="verification-handler",
                details={
                    "verification_type": verification_request["verification_type"],
                    "abuse_score": abuse_analysis.get("abuse_score"),
                    "expires_at": verification_request["expires_at"]
                },
                reasoning="Additional verification required due to abuse indicators"
            )
            
            return {
                "verification_required": True,
                "verification_type": verification_request["verification_type"],
                "message": self._get_verification_message(verification_request["verification_type"]),
                "expires_in_minutes": self.verification_timeout // 60
            }
            
        except Exception as e:
            logger.error(f"Error requiring verification: {e}")
            return {"verification_required": False, "error": str(e)}
    
    def _determine_verification_type(self, abuse_analysis: Dict) -> str:
        """Determine the type of verification required."""
        abuse_score = abuse_analysis.get("abuse_score", 0.0)
        indicators = abuse_analysis.get("indicators", {})
        
        if indicators.get("rate_limiting", {}).get("flagged"):
            return "phone_verification"
        elif indicators.get("duplicate_detection", {}).get("flagged"):
            return "email_verification"
        elif abuse_score > 0.7:
            return "manual_review"
        else:
            return "captcha_verification"
    
    def _get_verification_message(self, verification_type: str) -> str:
        """Get user-friendly verification message."""
        messages = {
            "phone_verification": "Please verify your phone number to continue",
            "email_verification": "Please verify your email address to continue",
            "captcha_verification": "Please complete the security verification",
            "manual_review": "Your complaint is being reviewed by our staff"
        }
        return messages.get(verification_type, "Additional verification required")


class AbuseRecordKeeper:
    """Manages abuse records and restrictions."""
    
    def __init__(self):
        self.abuse_records_key = "abuse_records"
        self.restrictions_key = "user_restrictions"
        self.restriction_duration = 86400  # 24 hours
    
    async def record_abuse_incident(self, submitter_id: str, incident_data: Dict) -> Dict:
        """Record an abuse incident."""
        try:
            logger.info(f"Recording abuse incident for submitter {submitter_id}")
            
            incident_record = {
                "submitter_id": submitter_id,
                "timestamp": datetime.utcnow().isoformat(),
                "incident_type": incident_data.get("incident_type", "unknown"),
                "abuse_score": incident_data.get("abuse_score", 0.0),
                "complaint_id": incident_data.get("complaint_id"),
                "details": incident_data.get("details", {})
            }
            
            # Store incident record
            record_key = f"{self.abuse_records_key}:{submitter_id}:{int(datetime.utcnow().timestamp())}"
            await redis_client.setex_async(record_key, 86400 * 30, json.dumps(incident_record))  # 30 days
            
            # Check if restrictions should be applied
            restriction_result = await self._check_and_apply_restrictions(submitter_id, incident_record)
            
            return {
                "recorded": True,
                "incident_id": record_key,
                "restrictions_applied": restriction_result.get("restricted", False),
                "restriction_details": restriction_result
            }
            
        except Exception as e:
            logger.error(f"Error recording abuse incident: {e}")
            return {"recorded": False, "error": str(e)}
    
    async def _check_and_apply_restrictions(self, submitter_id: str, incident_record: Dict) -> Dict:
        """Check if restrictions should be applied and apply them."""
        try:
            # Count recent incidents
            recent_incidents = await self._count_recent_incidents(submitter_id)
            
            # Apply restrictions based on incident count and severity
            if recent_incidents >= 3 or incident_record.get("abuse_score", 0) > 0.8:
                restriction = {
                    "submitter_id": submitter_id,
                    "restricted_at": datetime.utcnow().isoformat(),
                    "restriction_type": "temporary_block",
                    "duration_seconds": self.restriction_duration,
                    "reason": f"Multiple abuse incidents ({recent_incidents})",
                    "expires_at": (datetime.utcnow() + timedelta(seconds=self.restriction_duration)).isoformat()
                }
                
                # Apply restriction
                restriction_key = f"{self.restrictions_key}:{submitter_id}"
                await redis_client.setex_async(restriction_key, self.restriction_duration, json.dumps(restriction))
                
                # Log restriction
                audit_logger.log_entry(
                    complaint_id=incident_record.get("complaint_id", "system"),
                    action=AuditAction.USER_RESTRICTED,
                    actor=ActorType.SYSTEM,
                    actor_id="abuse-record-keeper",
                    details={
                        "submitter_id": submitter_id,
                        "restriction_type": "temporary_block",
                        "duration_hours": self.restriction_duration // 3600,
                        "incident_count": recent_incidents
                    },
                    reasoning=f"User restricted due to {recent_incidents} abuse incidents"
                )
                
                return {
                    "restricted": True,
                    "restriction_type": "temporary_block",
                    "duration_hours": self.restriction_duration // 3600,
                    "expires_at": restriction["expires_at"]
                }
            
            return {"restricted": False}
            
        except Exception as e:
            logger.error(f"Error checking restrictions: {e}")
            return {"restricted": False, "error": str(e)}
    
    async def _count_recent_incidents(self, submitter_id: str) -> int:
        """Count recent abuse incidents for a submitter."""
        try:
            # Get all keys for this submitter's incidents
            pattern = f"{self.abuse_records_key}:{submitter_id}:*"
            keys = await redis_client.keys_async(pattern)
            
            # Count incidents from the last 7 days
            cutoff_time = datetime.utcnow() - timedelta(days=7)
            recent_count = 0
            
            for key in keys:
                try:
                    # Extract timestamp from key
                    timestamp_str = key.split(":")[-1]
                    timestamp = datetime.fromtimestamp(int(timestamp_str))
                    
                    if timestamp > cutoff_time:
                        recent_count += 1
                except:
                    continue
            
            return recent_count
            
        except Exception as e:
            logger.error(f"Error counting recent incidents: {e}")
            return 0
    
    async def check_user_restrictions(self, submitter_id: str) -> Dict:
        """Check if a user is currently restricted."""
        try:
            restriction_key = f"{self.restrictions_key}:{submitter_id}"
            restriction_data = await redis_client.get_async(restriction_key)
            
            if restriction_data:
                restriction = json.loads(restriction_data)
                expires_at = datetime.fromisoformat(restriction["expires_at"])
                
                if datetime.utcnow() < expires_at:
                    return {
                        "restricted": True,
                        "restriction_type": restriction["restriction_type"],
                        "reason": restriction["reason"],
                        "expires_at": restriction["expires_at"],
                        "time_remaining_minutes": int((expires_at - datetime.utcnow()).total_seconds() // 60)
                    }
                else:
                    # Restriction expired, clean up
                    await redis_client.delete_async(restriction_key)
            
            return {"restricted": False}
            
        except Exception as e:
            logger.error(f"Error checking user restrictions: {e}")
            return {"restricted": False, "error": str(e)}


# Global instances
abuse_detector = AbuseDetector()
verification_handler = VerificationHandler()
abuse_record_keeper = AbuseRecordKeeper()