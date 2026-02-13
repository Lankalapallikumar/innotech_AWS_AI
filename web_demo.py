#!/usr/bin/env python3
"""
Web Demo for the Urban Civic Issue Prioritization System.
Provides a web interface to demonstrate the system capabilities.
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional

from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import uvicorn

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Pydantic models for API
class ComplaintSubmission(BaseModel):
    description: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    issue_type: Optional[str] = None


class ComplaintResponse(BaseModel):
    success: bool
    complaint_id: str
    severity: str
    assigned_department: str
    assigned_officer: str
    estimated_resolution: str
    analysis_summary: Dict
    next_steps: List[str]
    processing_time: str


class SystemStatus(BaseModel):
    status: str
    timestamp: str
    services_online: int
    total_services: int
    complaints_processed: int


# Mock data storage
complaints_db = {}
system_stats = {
    "complaints_processed": 0,
    "services_online": 10,
    "total_services": 10
}


class WebDemoProcessor:
    """Web demo processor for handling complaints."""
    
    def __init__(self):
        self.issue_types = [
            "road_maintenance", "garbage_collection", "water_issues", 
            "streetlight", "drainage", "noise_complaint", "general"
        ]
        
        self.departments = {
            "road_maintenance": "Public Works Department",
            "garbage_collection": "Sanitation Department", 
            "water_issues": "Water Utilities Department",
            "streetlight": "Electrical Services Department",
            "drainage": "Storm Water Management Department",
            "noise_complaint": "Code Enforcement Department",
            "general": "General Services Department"
        }
        
        self.officers = {
            "Public Works Department": ["Officer Johnson", "Officer Smith", "Officer Davis"],
            "Sanitation Department": ["Officer Wilson", "Officer Brown", "Officer Taylor"],
            "Water Utilities Department": ["Officer Anderson", "Officer Thomas", "Officer Jackson"],
            "Electrical Services Department": ["Officer White", "Officer Harris", "Officer Martin"],
            "Storm Water Management Department": ["Officer Thompson", "Officer Garcia", "Officer Martinez"],
            "Code Enforcement Department": ["Officer Lee", "Officer Kim", "Officer Chen"],
            "General Services Department": ["Officer Robinson", "Officer Clark", "Officer Rodriguez"]
        }
    
    async def process_complaint(self, complaint_data: Dict) -> Dict:
        """Process complaint through the AI pipeline."""
        try:
            complaint_id = f"WEB_{int(datetime.now().timestamp())}"
            
            # Step 1: Analyze content
            analysis = await self._analyze_content(complaint_data)
            
            # Step 2: Calculate severity
            severity = await self._calculate_severity(complaint_data, analysis)
            
            # Step 3: Route to department
            routing = await self._route_complaint(analysis, severity)
            
            # Step 4: Generate response
            result = {
                "success": True,
                "complaint_id": complaint_id,
                "severity": severity["level"],
                "assigned_department": routing["department"],
                "assigned_officer": routing["officer"],
                "estimated_resolution": routing["resolution_time"],
                "analysis_summary": {
                    "issue_type": analysis["issue_type"],
                    "confidence": analysis["confidence"],
                    "damage_level": analysis["damage_level"],
                    "urgency_level": analysis["urgency_level"]
                },
                "next_steps": routing["next_steps"],
                "processing_time": "< 1 second (demo mode)"
            }
            
            # Store complaint
            complaints_db[complaint_id] = {
                **complaint_data,
                **result,
                "submitted_at": datetime.now().isoformat(),
                "status": "assigned"
            }
            
            # Update stats
            system_stats["complaints_processed"] += 1
            
            logger.info(f"Processed complaint {complaint_id}: {severity['level']} -> {routing['department']}")
            return result
            
        except Exception as e:
            logger.error(f"Error processing complaint: {e}")
            return {
                "success": False,
                "error": str(e),
                "complaint_id": "unknown"
            }
    
    async def _analyze_content(self, complaint_data: Dict) -> Dict:
        """Analyze complaint content using mock AI."""
        description = complaint_data.get("description", "").lower()
        
        # Determine issue type
        issue_type = complaint_data.get("issue_type", "general")
        if not issue_type or issue_type == "general":
            if any(word in description for word in ["pothole", "road", "street", "pavement"]):
                issue_type = "road_maintenance"
            elif any(word in description for word in ["garbage", "trash", "waste", "collection"]):
                issue_type = "garbage_collection"
            elif any(word in description for word in ["water", "leak", "pipe", "flooding"]):
                issue_type = "water_issues"
            elif any(word in description for word in ["light", "streetlight", "lamp", "dark"]):
                issue_type = "streetlight"
            elif any(word in description for word in ["drain", "drainage", "storm", "sewer"]):
                issue_type = "drainage"
            elif any(word in description for word in ["noise", "loud", "sound", "music"]):
                issue_type = "noise_complaint"
        
        # Determine damage level
        damage_level = "medium"
        if any(word in description for word in ["severe", "major", "large", "huge", "dangerous"]):
            damage_level = "high"
        elif any(word in description for word in ["minor", "small", "little", "slight"]):
            damage_level = "low"
        
        # Determine urgency
        urgency_level = "medium"
        if any(word in description for word in ["urgent", "emergency", "critical", "immediate", "dangerous"]):
            urgency_level = "high"
        elif any(word in description for word in ["minor", "not urgent", "when possible"]):
            urgency_level = "low"
        
        # Calculate confidence
        confidence = 0.85
        if issue_type == "general":
            confidence = 0.65
        
        await asyncio.sleep(0.1)  # Simulate processing time
        
        return {
            "issue_type": issue_type,
            "damage_level": damage_level,
            "urgency_level": urgency_level,
            "confidence": confidence
        }
    
    async def _calculate_severity(self, complaint_data: Dict, analysis: Dict) -> Dict:
        """Calculate severity using weighted algorithm."""
        weights = {
            "damage_level": 0.4,
            "urgency_level": 0.3,
            "location_risk": 0.2,
            "frequency": 0.1
        }
        
        level_scores = {"low": 0.2, "medium": 0.6, "high": 1.0}
        
        damage_score = level_scores.get(analysis["damage_level"], 0.6)
        urgency_score = level_scores.get(analysis["urgency_level"], 0.6)
        
        # Location risk (mock)
        location_risk = 0.5
        if complaint_data.get("latitude") and complaint_data.get("longitude"):
            lat = float(complaint_data["latitude"])
            if lat > 40.75:  # High-risk area simulation
                location_risk = 0.8
        
        frequency_score = 0.4  # Mock frequency
        
        severity_score = (
            damage_score * weights["damage_level"] +
            urgency_score * weights["urgency_level"] +
            location_risk * weights["location_risk"] +
            frequency_score * weights["frequency"]
        )
        
        if severity_score >= 0.8:
            level = "critical"
        elif severity_score >= 0.6:
            level = "high"
        elif severity_score >= 0.4:
            level = "medium"
        else:
            level = "low"
        
        return {
            "level": level,
            "score": severity_score,
            "reasoning": f"Based on {analysis['damage_level']} damage, {analysis['urgency_level']} urgency"
        }
    
    async def _route_complaint(self, analysis: Dict, severity: Dict) -> Dict:
        """Route complaint to appropriate department."""
        issue_type = analysis["issue_type"]
        severity_level = severity["level"]
        
        department = self.departments.get(issue_type, "General Services Department")
        officer = self.officers[department][0]  # Simple assignment
        
        resolution_times = {
            "critical": "2-4 hours",
            "high": "24-48 hours", 
            "medium": "3-7 days",
            "low": "1-2 weeks"
        }
        
        resolution_time = resolution_times.get(severity_level, "3-7 days")
        
        next_steps = [
            f"Complaint assigned to {department}",
            f"Officer {officer} will handle the case",
            f"Expected resolution: {resolution_time}",
            "You will receive status updates via your preferred contact method"
        ]
        
        return {
            "department": department,
            "officer": officer,
            "resolution_time": resolution_time,
            "next_steps": next_steps
        }


# Initialize FastAPI app
app = FastAPI(
    title="Urban Civic Issue Prioritization System",
    description="AI-powered municipal complaint processing system",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

processor = WebDemoProcessor()


@app.get("/", response_class=HTMLResponse)
async def home():
    """Serve the main web interface."""
    html_content = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Urban Civic Issue Prioritization System</title>
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body { 
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                min-height: 100vh;
                padding: 20px;
            }
            .container { 
                max-width: 1200px; 
                margin: 0 auto; 
                background: white; 
                border-radius: 15px; 
                box-shadow: 0 20px 40px rgba(0,0,0,0.1);
                overflow: hidden;
            }
            .header { 
                background: linear-gradient(135deg, #2c3e50 0%, #34495e 100%);
                color: white; 
                padding: 30px; 
                text-align: center; 
            }
            .header h1 { font-size: 2.5em; margin-bottom: 10px; }
            .header p { font-size: 1.2em; opacity: 0.9; }
            .main-content { padding: 40px; }
            .form-section { 
                background: #f8f9fa; 
                padding: 30px; 
                border-radius: 10px; 
                margin-bottom: 30px;
                border-left: 5px solid #667eea;
            }
            .form-group { margin-bottom: 20px; }
            .form-group label { 
                display: block; 
                margin-bottom: 8px; 
                font-weight: 600; 
                color: #2c3e50;
            }
            .form-group input, .form-group textarea, .form-group select { 
                width: 100%; 
                padding: 12px; 
                border: 2px solid #e9ecef; 
                border-radius: 8px; 
                font-size: 16px;
                transition: border-color 0.3s;
            }
            .form-group input:focus, .form-group textarea:focus, .form-group select:focus { 
                outline: none; 
                border-color: #667eea; 
            }
            .form-group textarea { height: 120px; resize: vertical; }
            .form-row { display: flex; gap: 20px; }
            .form-row .form-group { flex: 1; }
            .submit-btn { 
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white; 
                padding: 15px 40px; 
                border: none; 
                border-radius: 8px; 
                font-size: 18px; 
                font-weight: 600;
                cursor: pointer; 
                transition: transform 0.2s;
                width: 100%;
            }
            .submit-btn:hover { transform: translateY(-2px); }
            .submit-btn:disabled { 
                opacity: 0.6; 
                cursor: not-allowed; 
                transform: none;
            }
            .result-section { 
                margin-top: 30px; 
                padding: 30px; 
                background: #e8f5e8; 
                border-radius: 10px; 
                border-left: 5px solid #28a745;
                display: none;
            }
            .result-section.error { 
                background: #f8e8e8; 
                border-left-color: #dc3545; 
            }
            .result-header { 
                font-size: 1.5em; 
                font-weight: 600; 
                margin-bottom: 20px; 
                color: #2c3e50;
            }
            .result-grid { 
                display: grid; 
                grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); 
                gap: 20px; 
                margin-bottom: 20px;
            }
            .result-item { 
                background: white; 
                padding: 15px; 
                border-radius: 8px; 
                box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            }
            .result-item strong { color: #2c3e50; }
            .next-steps { 
                background: white; 
                padding: 20px; 
                border-radius: 8px; 
                margin-top: 20px;
            }
            .next-steps h4 { margin-bottom: 15px; color: #2c3e50; }
            .next-steps ul { list-style: none; }
            .next-steps li { 
                padding: 8px 0; 
                border-bottom: 1px solid #eee; 
                position: relative;
                padding-left: 25px;
            }
            .next-steps li:before { 
                content: "✓"; 
                position: absolute; 
                left: 0; 
                color: #28a745; 
                font-weight: bold;
            }
            .loading { 
                text-align: center; 
                padding: 20px; 
                display: none;
            }
            .loading-spinner { 
                border: 4px solid #f3f3f3; 
                border-top: 4px solid #667eea; 
                border-radius: 50%; 
                width: 40px; 
                height: 40px; 
                animation: spin 1s linear infinite; 
                margin: 0 auto 15px;
            }
            @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }
            .stats-section { 
                display: grid; 
                grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); 
                gap: 20px; 
                margin-bottom: 30px;
            }
            .stat-card { 
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white; 
                padding: 20px; 
                border-radius: 10px; 
                text-align: center;
            }
            .stat-number { font-size: 2em; font-weight: bold; }
            .stat-label { opacity: 0.9; margin-top: 5px; }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>🏛️ Urban Civic Issue Prioritization System</h1>
                <p>AI-powered municipal complaint processing and routing</p>
            </div>
            
            <div class="main-content">
                <div class="stats-section">
                    <div class="stat-card">
                        <div class="stat-number" id="complaintsProcessed">0</div>
                        <div class="stat-label">Complaints Processed</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-number" id="servicesOnline">10</div>
                        <div class="stat-label">Services Online</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-number">< 30s</div>
                        <div class="stat-label">Avg Processing Time</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-number">99.9%</div>
                        <div class="stat-label">System Uptime</div>
                    </div>
                </div>

                <div class="form-section">
                    <h2>Submit a Civic Issue Complaint</h2>
                    <form id="complaintForm">
                        <div class="form-group">
                            <label for="description">Describe the Issue *</label>
                            <textarea id="description" name="description" required 
                                placeholder="Please provide a detailed description of the civic issue you're reporting..."></textarea>
                        </div>
                        
                        <div class="form-row">
                            <div class="form-group">
                                <label for="issueType">Issue Type</label>
                                <select id="issueType" name="issue_type">
                                    <option value="">Auto-detect from description</option>
                                    <option value="road_maintenance">Road Maintenance</option>
                                    <option value="garbage_collection">Garbage Collection</option>
                                    <option value="water_issues">Water Issues</option>
                                    <option value="streetlight">Street Lighting</option>
                                    <option value="drainage">Drainage</option>
                                    <option value="noise_complaint">Noise Complaint</option>
                                    <option value="general">General</option>
                                </select>
                            </div>
                        </div>
                        
                        <div class="form-row">
                            <div class="form-group">
                                <label for="latitude">Latitude (Optional)</label>
                                <input type="number" id="latitude" name="latitude" step="any" 
                                    placeholder="e.g., 40.7128">
                            </div>
                            <div class="form-group">
                                <label for="longitude">Longitude (Optional)</label>
                                <input type="number" id="longitude" name="longitude" step="any" 
                                    placeholder="e.g., -74.0060">
                            </div>
                        </div>
                        
                        <div class="form-row">
                            <div class="form-group">
                                <label for="contactPhone">Phone Number (Optional)</label>
                                <input type="tel" id="contactPhone" name="contact_phone" 
                                    placeholder="e.g., +1234567890">
                            </div>
                            <div class="form-group">
                                <label for="contactEmail">Email Address (Optional)</label>
                                <input type="email" id="contactEmail" name="contact_email" 
                                    placeholder="e.g., citizen@example.com">
                            </div>
                        </div>
                        
                        <button type="submit" class="submit-btn">🚀 Submit Complaint</button>
                    </form>
                </div>
                
                <div class="loading" id="loading">
                    <div class="loading-spinner"></div>
                    <p>Processing your complaint through our AI system...</p>
                </div>
                
                <div class="result-section" id="resultSection">
                    <div class="result-header" id="resultHeader">Complaint Processed Successfully!</div>
                    <div class="result-grid" id="resultGrid"></div>
                    <div class="next-steps" id="nextSteps"></div>
                </div>
            </div>
        </div>

        <script>
            // Update stats on page load
            async function updateStats() {
                try {
                    const response = await fetch('/api/status');
                    const data = await response.json();
                    document.getElementById('complaintsProcessed').textContent = data.complaints_processed;
                    document.getElementById('servicesOnline').textContent = data.services_online;
                } catch (error) {
                    console.error('Error updating stats:', error);
                }
            }

            // Handle form submission
            document.getElementById('complaintForm').addEventListener('submit', async function(e) {
                e.preventDefault();
                
                const formData = new FormData(e.target);
                const data = Object.fromEntries(formData.entries());
                
                // Convert numeric fields
                if (data.latitude) data.latitude = parseFloat(data.latitude);
                if (data.longitude) data.longitude = parseFloat(data.longitude);
                
                // Show loading
                document.getElementById('loading').style.display = 'block';
                document.getElementById('resultSection').style.display = 'none';
                
                try {
                    const response = await fetch('/api/complaints', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify(data)
                    });
                    
                    const result = await response.json();
                    
                    // Hide loading
                    document.getElementById('loading').style.display = 'none';
                    
                    if (result.success) {
                        displayResult(result);
                        updateStats(); // Refresh stats
                    } else {
                        displayError(result.error || 'Processing failed');
                    }
                } catch (error) {
                    document.getElementById('loading').style.display = 'none';
                    displayError('Network error: ' + error.message);
                }
            });
            
            function displayResult(result) {
                const resultSection = document.getElementById('resultSection');
                const resultGrid = document.getElementById('resultGrid');
                const nextSteps = document.getElementById('nextSteps');
                
                resultSection.className = 'result-section';
                resultSection.style.display = 'block';
                
                resultGrid.innerHTML = `
                    <div class="result-item">
                        <strong>Complaint ID:</strong><br>
                        ${result.complaint_id}
                    </div>
                    <div class="result-item">
                        <strong>Severity Level:</strong><br>
                        <span style="color: ${getSeverityColor(result.severity)}">${result.severity.toUpperCase()}</span>
                    </div>
                    <div class="result-item">
                        <strong>Assigned Department:</strong><br>
                        ${result.assigned_department}
                    </div>
                    <div class="result-item">
                        <strong>Assigned Officer:</strong><br>
                        ${result.assigned_officer}
                    </div>
                    <div class="result-item">
                        <strong>Issue Type:</strong><br>
                        ${result.analysis_summary.issue_type.replace('_', ' ').toUpperCase()}
                    </div>
                    <div class="result-item">
                        <strong>AI Confidence:</strong><br>
                        ${(result.analysis_summary.confidence * 100).toFixed(1)}%
                    </div>
                    <div class="result-item">
                        <strong>Estimated Resolution:</strong><br>
                        ${result.estimated_resolution}
                    </div>
                    <div class="result-item">
                        <strong>Processing Time:</strong><br>
                        ${result.processing_time}
                    </div>
                `;
                
                nextSteps.innerHTML = `
                    <h4>Next Steps:</h4>
                    <ul>
                        ${result.next_steps.map(step => `<li>${step}</li>`).join('')}
                    </ul>
                `;
            }
            
            function displayError(error) {
                const resultSection = document.getElementById('resultSection');
                const resultGrid = document.getElementById('resultGrid');
                
                resultSection.className = 'result-section error';
                resultSection.style.display = 'block';
                
                document.getElementById('resultHeader').textContent = 'Processing Error';
                resultGrid.innerHTML = `
                    <div class="result-item">
                        <strong>Error:</strong><br>
                        ${error}
                    </div>
                `;
                document.getElementById('nextSteps').innerHTML = '';
            }
            
            function getSeverityColor(severity) {
                const colors = {
                    'critical': '#dc3545',
                    'high': '#fd7e14', 
                    'medium': '#ffc107',
                    'low': '#28a745'
                };
                return colors[severity] || '#6c757d';
            }
            
            // Load stats on page load
            updateStats();
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


@app.post("/api/complaints", response_model=ComplaintResponse)
async def submit_complaint(complaint: ComplaintSubmission):
    """Submit a new complaint for processing."""
    try:
        complaint_data = complaint.dict()
        result = await processor.process_complaint(complaint_data)
        
        if result["success"]:
            return ComplaintResponse(**result)
        else:
            raise HTTPException(status_code=500, detail=result.get("error", "Processing failed"))
            
    except Exception as e:
        logger.error(f"Error in complaint submission: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/complaints/{complaint_id}")
async def get_complaint(complaint_id: str):
    """Get complaint details by ID."""
    if complaint_id not in complaints_db:
        raise HTTPException(status_code=404, detail="Complaint not found")
    
    return complaints_db[complaint_id]


@app.get("/api/status", response_model=SystemStatus)
async def get_system_status():
    """Get system status and statistics."""
    return SystemStatus(
        status="operational",
        timestamp=datetime.now().isoformat(),
        services_online=system_stats["services_online"],
        total_services=system_stats["total_services"],
        complaints_processed=system_stats["complaints_processed"]
    )


@app.get("/api/complaints")
async def list_complaints():
    """List all processed complaints."""
    return {
        "complaints": list(complaints_db.values()),
        "total": len(complaints_db)
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0",
        "services": {
            "web_interface": "operational",
            "complaint_processor": "operational",
            "ai_analysis": "operational"
        }
    }


if __name__ == "__main__":
    print("🚀 Starting Urban Civic Issue Prioritization System Web Demo...")
    print("📍 Access the application at: http://localhost:8000")
    print("📊 API Documentation at: http://localhost:8000/docs")
    print("🔍 Health Check at: http://localhost:8000/health")
    print()
    
    uvicorn.run(
        "web_demo:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
        log_level="info"
    )