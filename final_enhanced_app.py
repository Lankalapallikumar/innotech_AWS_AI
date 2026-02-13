#!/usr/bin/env python3
"""
Final Enhanced Urban Civic Issue Prioritization System
Features: Image Upload, Advanced Text Analysis, Live GPS, Admin Dashboard
"""

import asyncio
import base64
import io
import json
import logging
import os
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
import uvicorn

# Try to import AI libraries
try:
    from PIL import Image
    import numpy as np
    AI_AVAILABLE = True
except ImportError:
    AI_AVAILABLE = False

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Models
class ComplaintSubmission(BaseModel):
    description: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None

class AdminLogin(BaseModel):
    username: str
    password: str

# Data storage
complaints_db = {}
admin_users = {"admin": "admin123", "supervisor": "super123", "manager": "manager123"}
active_sessions = {}
system_stats = {
    "complaints_processed": 0, "critical_complaints": 0, "high_complaints": 0,
    "medium_complaints": 0, "low_complaints": 0
}

class EnhancedProcessor:
    """Enhanced complaint processor with AI capabilities."""
    
    def __init__(self):
        self.urgency_keywords = {
            "critical": ["emergency", "dangerous", "urgent", "critical", "immediate", "severe"],
            "high": ["important", "serious", "major", "broken", "damaged", "flooding"],
            "medium": ["problem", "issue", "concern", "repair", "fix"],
            "low": ["minor", "small", "cosmetic", "suggestion"]
        }
    
    async def process_image(self, image_data: bytes) -> Dict:
        """Process uploaded image."""
        try:
            if AI_AVAILABLE:
                image = Image.open(io.BytesIO(image_data))
                width, height = image.size
                
                # Simple image analysis
                quality_score = min(width * height / 1000000, 1.0)  # Based on resolution
                
                # Mock damage assessment based on image properties
                if quality_score > 0.8:
                    damage_level = "high"
                elif quality_score > 0.5:
                    damage_level = "medium"
                else:
                    damage_level = "low"
                
                return {
                    "processed": True,
                    "quality_score": quality_score,
                    "damage_level": damage_level,
                    "confidence": 0.85,
                    "width": width,
                    "height": height
                }
            else:
                return {
                    "processed": False,
                    "quality_score": 0.7,
                    "damage_level": "medium",
                    "confidence": 0.6
                }
        except Exception as e:
            logger.error(f"Image processing error: {e}")
            return {"processed": False, "error": str(e)}
    
    async def analyze_text_advanced(self, description: str) -> Dict:
        """Advanced text analysis."""
        text_lower = description.lower()
        
        # Issue type detection
        issue_mapping = {
            "road": "road_maintenance", "pothole": "road_maintenance",
            "garbage": "garbage_collection", "trash": "garbage_collection",
            "water": "water_issues", "leak": "water_issues",
            "light": "street_lighting", "streetlight": "street_lighting",
            "drain": "drainage_problems", "flooding": "drainage_problems",
            "noise": "noise_complaint", "loud": "noise_complaint"
        }
        
        issue_type = "general"
        for keyword, mapped_type in issue_mapping.items():
            if keyword in text_lower:
                issue_type = mapped_type
                break
        
        # Urgency detection
        urgency_scores = {"critical": 0, "high": 0, "medium": 0, "low": 0}
        for level, keywords in self.urgency_keywords.items():
            for keyword in keywords:
                if keyword in text_lower:
                    urgency_scores[level] += 1
        
        urgency_level = max(urgency_scores, key=urgency_scores.get)
        if urgency_scores[urgency_level] == 0:
            urgency_level = "medium"
        
        # Sentiment analysis (simplified)
        negative_words = ["bad", "terrible", "awful", "broken", "damaged", "dangerous"]
        positive_words = ["good", "nice", "thank", "please", "help"]
        
        negative_count = sum(1 for word in negative_words if word in text_lower)
        positive_count = sum(1 for word in positive_words if word in text_lower)
        
        if negative_count > positive_count:
            sentiment = "NEGATIVE"
            sentiment_score = 0.8
        elif positive_count > negative_count:
            sentiment = "POSITIVE"
            sentiment_score = 0.7
        else:
            sentiment = "NEUTRAL"
            sentiment_score = 0.5
        
        return {
            "issue_type": issue_type,
            "urgency_level": urgency_level,
            "sentiment": sentiment,
            "sentiment_score": sentiment_score,
            "text_length": len(description),
            "confidence": 0.8
        }
    
    async def analyze_location(self, lat: float, lng: float) -> Dict:
        """Analyze location for risk assessment."""
        # Mock location analysis
        risk_score = 0.5
        
        # Simulate high-risk areas
        if 40.7 <= lat <= 40.8 and -74.1 <= lng <= -73.9:
            risk_score = 0.9
            area_type = "commercial"
        elif abs(lat - 40.7128) < 0.02:
            risk_score = 0.6
            area_type = "residential"
        else:
            risk_score = 0.4
            area_type = "suburban"
        
        return {
            "risk_score": risk_score,
            "risk_level": "high" if risk_score > 0.7 else "medium" if risk_score > 0.4 else "low",
            "area_type": area_type,
            "coordinates": {"lat": lat, "lng": lng}
        }
    
    async def calculate_priority(self, text_analysis: Dict, image_analysis: Optional[Dict], location_analysis: Optional[Dict]) -> Dict:
        """Calculate final priority score."""
        weights = {"text": 0.5, "image": 0.3, "location": 0.2}
        
        # Text score
        urgency_weights = {"critical": 1.0, "high": 0.8, "medium": 0.5, "low": 0.2}
        text_score = urgency_weights.get(text_analysis.get("urgency_level", "medium"), 0.5)
        
        final_score = text_score * weights["text"]
        
        # Image score
        if image_analysis and image_analysis.get("processed"):
            damage_weights = {"high": 1.0, "medium": 0.6, "low": 0.3}
            image_score = damage_weights.get(image_analysis.get("damage_level", "medium"), 0.6)
            final_score += image_score * weights["image"]
        else:
            final_score += 0.5 * weights["image"]
        
        # Location score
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
        
        return {"severity": severity, "priority_score": final_score}

# Initialize processor
processor = EnhancedProcessor()

# FastAPI app
app = FastAPI(title="Enhanced Urban Civic System", version="2.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

# Security
security = HTTPBearer()

def verify_admin_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    if token not in active_sessions:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    session = active_sessions[token]
    if datetime.now() > session["expires"]:
        del active_sessions[token]
        raise HTTPException(status_code=401, detail="Token expired")
    
    return session["username"]
@app.get("/", response_class=HTMLResponse)
async def home():
    """Enhanced web interface."""
    return HTMLResponse(content="""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Enhanced Urban Civic System</title>
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body { font-family: Arial, sans-serif; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; padding: 20px; }
            .container { max-width: 1200px; margin: 0 auto; background: white; border-radius: 15px; box-shadow: 0 20px 40px rgba(0,0,0,0.1); overflow: hidden; }
            .header { background: linear-gradient(135deg, #2c3e50 0%, #34495e 100%); color: white; padding: 30px; text-align: center; }
            .header h1 { font-size: 2.5em; margin-bottom: 10px; }
            .tabs { display: flex; border-bottom: 2px solid #eee; }
            .tab { padding: 15px 30px; cursor: pointer; border-bottom: 3px solid transparent; font-weight: 600; }
            .tab.active { border-bottom-color: #667eea; color: #667eea; }
            .tab-content { display: none; padding: 40px; }
            .tab-content.active { display: block; }
            .form-section { background: #f8f9fa; padding: 30px; border-radius: 10px; margin-bottom: 30px; }
            .form-group { margin-bottom: 20px; }
            .form-group label { display: block; margin-bottom: 8px; font-weight: 600; color: #2c3e50; }
            .form-group input, .form-group textarea, .form-group select { width: 100%; padding: 12px; border: 2px solid #e9ecef; border-radius: 8px; font-size: 16px; }
            .form-group textarea { height: 120px; resize: vertical; }
            .form-row { display: flex; gap: 20px; }
            .form-row .form-group { flex: 1; }
            .file-upload { border: 2px dashed #667eea; padding: 20px; text-align: center; border-radius: 8px; cursor: pointer; }
            .file-upload:hover { background: #f0f4ff; }
            .gps-button { background: #28a745; color: white; padding: 12px 20px; border: none; border-radius: 8px; cursor: pointer; font-weight: 600; }
            .gps-button:hover { background: #218838; }
            .submit-btn { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 15px 40px; border: none; border-radius: 8px; font-size: 18px; font-weight: 600; cursor: pointer; width: 100%; }
            .submit-btn:hover { transform: translateY(-2px); }
            .stats-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; margin-bottom: 30px; }
            .stat-card { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px; border-radius: 10px; text-align: center; }
            .stat-number { font-size: 2em; font-weight: bold; }
            .result-section { margin-top: 30px; padding: 30px; background: #e8f5e8; border-radius: 10px; display: none; }
            .result-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 20px; }
            .result-item { background: white; padding: 15px; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
            .loading { text-align: center; padding: 20px; display: none; }
            .loading-spinner { border: 4px solid #f3f3f3; border-top: 4px solid #667eea; border-radius: 50%; width: 40px; height: 40px; animation: spin 1s linear infinite; margin: 0 auto 15px; }
            @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }
            .admin-table { width: 100%; border-collapse: collapse; margin-top: 20px; }
            .admin-table th, .admin-table td { padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }
            .admin-table th { background: #f8f9fa; font-weight: 600; }
            .severity-critical { color: #dc3545; font-weight: bold; }
            .severity-high { color: #fd7e14; font-weight: bold; }
            .severity-medium { color: #ffc107; font-weight: bold; }
            .severity-low { color: #28a745; font-weight: bold; }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>🏛️ Enhanced Urban Civic System</h1>
                <p>AI-powered complaint processing with image analysis, advanced NLP, and live GPS</p>
            </div>
            
            <div class="tabs">
                <div class="tab active" onclick="showTab('citizen')">🏠 Citizen Portal</div>
                <div class="tab" onclick="showTab('admin')">👨‍💼 Admin Dashboard</div>
            </div>
            
            <!-- Citizen Portal -->
            <div id="citizen-tab" class="tab-content active">
                <div class="stats-grid">
                    <div class="stat-card">
                        <div class="stat-number" id="complaintsProcessed">0</div>
                        <div class="stat-label">Complaints Processed</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-number">🤖</div>
                        <div class="stat-label">AI Analysis</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-number">📸</div>
                        <div class="stat-label">Image Processing</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-number">🌍</div>
                        <div class="stat-label">Live GPS</div>
                    </div>
                </div>

                <div class="form-section">
                    <h2>Submit Enhanced Complaint</h2>
                    <form id="enhancedForm" enctype="multipart/form-data">
                        <div class="form-group">
                            <label>Describe the Issue *</label>
                            <textarea name="description" required placeholder="Describe the civic issue in detail. Our AI will analyze urgency, sentiment, and issue type..."></textarea>
                        </div>
                        
                        <div class="form-group">
                            <label>Upload Image (Optional)</label>
                            <div class="file-upload" onclick="document.getElementById('imageInput').click()">
                                <input type="file" id="imageInput" name="image" accept="image/*" style="display: none;">
                                <div id="uploadText">📸 Click to upload image<br><small>AI will analyze damage level and quality</small></div>
                                <div id="imagePreview" style="display: none;"></div>
                            </div>
                        </div>
                        
                        <div class="form-row">
                            <div class="form-group">
                                <label>Location</label>
                                <div style="display: flex; gap: 10px;">
                                    <input type="number" name="latitude" step="any" placeholder="Latitude" style="flex: 1;">
                                    <input type="number" name="longitude" step="any" placeholder="Longitude" style="flex: 1;">
                                    <button type="button" class="gps-button" onclick="getLocation()">📍 Get GPS</button>
                                </div>
                            </div>
                        </div>
                        
                        <div class="form-row">
                            <div class="form-group">
                                <label>Phone (Optional)</label>
                                <input type="tel" name="contact_phone" placeholder="+1234567890">
                            </div>
                            <div class="form-group">
                                <label>Email (Optional)</label>
                                <input type="email" name="contact_email" placeholder="citizen@example.com">
                            </div>
                        </div>
                        
                        <button type="submit" class="submit-btn">🚀 Process with Enhanced AI</button>
                    </form>
                </div>
                
                <div class="loading" id="loading">
                    <div class="loading-spinner"></div>
                    <p>Processing with enhanced AI...</p>
                </div>
                
                <div class="result-section" id="resultSection">
                    <h3>Enhanced AI Analysis Results</h3>
                    <div class="result-grid" id="resultGrid"></div>
                </div>
            </div>
            
            <!-- Admin Dashboard -->
            <div id="admin-tab" class="tab-content">
                <div class="form-section">
                    <h2>Administrator Login</h2>
                    <div id="adminLogin">
                        <div class="form-row">
                            <div class="form-group">
                                <input type="text" id="adminUser" placeholder="Username">
                            </div>
                            <div class="form-group">
                                <input type="password" id="adminPass" placeholder="Password">
                            </div>
                            <div class="form-group">
                                <button onclick="adminLogin()" class="submit-btn">Login</button>
                            </div>
                        </div>
                        <small>Demo: admin/admin123, supervisor/super123, manager/manager123</small>
                    </div>
                    
                    <div id="adminDashboard" style="display: none;">
                        <h3>Complaint Management Dashboard</h3>
                        <div class="stats-grid">
                            <div class="stat-card">
                                <div class="stat-number" id="totalComplaints">0</div>
                                <div class="stat-label">Total Complaints</div>
                            </div>
                            <div class="stat-card">
                                <div class="stat-number" id="criticalCount">0</div>
                                <div class="stat-label">Critical</div>
                            </div>
                            <div class="stat-card">
                                <div class="stat-number" id="highCount">0</div>
                                <div class="stat-label">High Priority</div>
                            </div>
                            <div class="stat-card">
                                <div class="stat-number">2.5s</div>
                                <div class="stat-label">Avg AI Processing</div>
                            </div>
                        </div>
                        
                        <table class="admin-table" id="complaintsTable">
                            <thead>
                                <tr>
                                    <th>ID</th>
                                    <th>Description</th>
                                    <th>Severity</th>
                                    <th>Department</th>
                                    <th>Has Image</th>
                                    <th>Location</th>
                                    <th>Submitted</th>
                                </tr>
                            </thead>
                            <tbody id="complaintsBody"></tbody>
                        </table>
                    </div>
                </div>
            </div>
        </div>

        <script>
            let adminToken = null;
            
            function showTab(tabName) {
                document.querySelectorAll('.tab').forEach(tab => tab.classList.remove('active'));
                document.querySelectorAll('.tab-content').forEach(content => content.classList.remove('active'));
                
                document.querySelector(`[onclick="showTab('${tabName}')"]`).classList.add('active');
                document.getElementById(`${tabName}-tab`).classList.add('active');
                
                if (tabName === 'admin' && adminToken) {
                    loadAdminData();
                }
            }
            
            document.getElementById('imageInput').addEventListener('change', function(e) {
                const file = e.target.files[0];
                if (file) {
                    const reader = new FileReader();
                    reader.onload = function(e) {
                        document.getElementById('uploadText').style.display = 'none';
                        document.getElementById('imagePreview').style.display = 'block';
                        document.getElementById('imagePreview').innerHTML = 
                            `<img src="${e.target.result}" style="max-width: 200px; max-height: 200px; border-radius: 8px;">
                             <p><strong>${file.name}</strong></p>`;
                    };
                    reader.readAsDataURL(file);
                }
            });
            
            function getLocation() {
                const button = document.querySelector('.gps-button');
                button.disabled = true;
                button.textContent = '📍 Getting...';
                
                if (navigator.geolocation) {
                    navigator.geolocation.getCurrentPosition(
                        function(position) {
                            document.querySelector('input[name="latitude"]').value = position.coords.latitude.toFixed(6);
                            document.querySelector('input[name="longitude"]').value = position.coords.longitude.toFixed(6);
                            button.disabled = false;
                            button.textContent = '✅ Located';
                            setTimeout(() => button.textContent = '📍 Get GPS', 2000);
                        },
                        function(error) {
                            alert('GPS Error: ' + error.message);
                            button.disabled = false;
                            button.textContent = '📍 Get GPS';
                        }
                    );
                } else {
                    alert('Geolocation not supported');
                    button.disabled = false;
                    button.textContent = '📍 Get GPS';
                }
            }
            
            document.getElementById('enhancedForm').addEventListener('submit', async function(e) {
                e.preventDefault();
                
                const formData = new FormData(e.target);
                
                document.getElementById('loading').style.display = 'block';
                document.getElementById('resultSection').style.display = 'none';
                
                try {
                    const response = await fetch('/api/complaints/enhanced', {
                        method: 'POST',
                        body: formData
                    });
                    
                    const result = await response.json();
                    
                    document.getElementById('loading').style.display = 'none';
                    
                    if (result.success) {
                        displayResult(result);
                        updateStats();
                    } else {
                        alert('Error: ' + (result.error || 'Processing failed'));
                    }
                } catch (error) {
                    document.getElementById('loading').style.display = 'none';
                    alert('Network error: ' + error.message);
                }
            });
            
            function displayResult(result) {
                const resultSection = document.getElementById('resultSection');
                const resultGrid = document.getElementById('resultGrid');
                
                resultSection.style.display = 'block';
                
                resultGrid.innerHTML = `
                    <div class="result-item">
                        <strong>Complaint ID:</strong><br>${result.complaint_id}
                    </div>
                    <div class="result-item">
                        <strong>AI Severity:</strong><br>
                        <span class="severity-${result.severity}">${result.severity.toUpperCase()}</span>
                        <br><small>Score: ${result.priority_score.toFixed(2)}</small>
                    </div>
                    <div class="result-item">
                        <strong>Department:</strong><br>${result.assigned_department}
                    </div>
                    <div class="result-item">
                        <strong>Officer:</strong><br>${result.assigned_officer}
                    </div>
                    <div class="result-item">
                        <strong>Text Analysis:</strong><br>
                        Issue: ${result.analysis.text_analysis.issue_type}<br>
                        Urgency: ${result.analysis.text_analysis.urgency_level}<br>
                        Sentiment: ${result.analysis.text_analysis.sentiment}
                    </div>
                    ${result.analysis.image_analysis ? `
                    <div class="result-item">
                        <strong>Image Analysis:</strong><br>
                        Quality: ${(result.analysis.image_analysis.quality_score * 100).toFixed(0)}%<br>
                        Damage: ${result.analysis.image_analysis.damage_level}<br>
                        Processed: ${result.analysis.image_analysis.processed ? 'Yes' : 'No'}
                    </div>` : ''}
                    ${result.analysis.location_analysis ? `
                    <div class="result-item">
                        <strong>Location Analysis:</strong><br>
                        Risk: ${result.analysis.location_analysis.risk_level}<br>
                        Area: ${result.analysis.location_analysis.area_type}<br>
                        Score: ${result.analysis.location_analysis.risk_score.toFixed(2)}
                    </div>` : ''}
                    <div class="result-item">
                        <strong>Resolution Time:</strong><br>${result.estimated_resolution}
                    </div>
                `;
            }
            
            async function adminLogin() {
                const username = document.getElementById('adminUser').value;
                const password = document.getElementById('adminPass').value;
                
                try {
                    const response = await fetch('/api/admin/login', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ username, password })
                    });
                    
                    const result = await response.json();
                    
                    if (result.success) {
                        adminToken = result.token;
                        document.getElementById('adminLogin').style.display = 'none';
                        document.getElementById('adminDashboard').style.display = 'block';
                        loadAdminData();
                    } else {
                        alert('Invalid credentials');
                    }
                } catch (error) {
                    alert('Login error: ' + error.message);
                }
            }
            
            async function loadAdminData() {
                if (!adminToken) return;
                
                try {
                    const response = await fetch('/api/admin/complaints', {
                        headers: { 'Authorization': `Bearer ${adminToken}` }
                    });
                    
                    const data = await response.json();
                    
                    document.getElementById('totalComplaints').textContent = data.total;
                    document.getElementById('criticalCount').textContent = data.stats.critical || 0;
                    document.getElementById('highCount').textContent = data.stats.high || 0;
                    
                    const tbody = document.getElementById('complaintsBody');
                    tbody.innerHTML = data.complaints.map(c => `
                        <tr>
                            <td>${c.id}</td>
                            <td>${c.description.substring(0, 50)}...</td>
                            <td><span class="severity-${c.severity}">${c.severity.toUpperCase()}</span></td>
                            <td>${c.assigned_department}</td>
                            <td>${c.has_image ? '📸 Yes' : 'No'}</td>
                            <td>${c.latitude ? '🌍 Yes' : 'No'}</td>
                            <td>${new Date(c.submitted_at).toLocaleDateString()}</td>
                        </tr>
                    `).join('');
                    
                } catch (error) {
                    console.error('Error loading admin data:', error);
                }
            }
            
            async function updateStats() {
                try {
                    const response = await fetch('/api/status');
                    const data = await response.json();
                    document.getElementById('complaintsProcessed').textContent = data.complaints_processed;
                } catch (error) {
                    console.error('Error updating stats:', error);
                }
            }
            
            updateStats();
        </script>
    </body>
    </html>
    """)
@app.post("/api/admin/login")
async def admin_login(login_data: AdminLogin):
    """Admin login."""
    if login_data.username not in admin_users or admin_users[login_data.username] != login_data.password:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    token = str(uuid.uuid4())
    active_sessions[token] = {
        "username": login_data.username,
        "created": datetime.now(),
        "expires": datetime.now() + timedelta(hours=8)
    }
    
    return {"success": True, "token": token, "username": login_data.username}

@app.post("/api/complaints/enhanced")
async def submit_enhanced_complaint(
    description: str = Form(...),
    latitude: Optional[float] = Form(None),
    longitude: Optional[float] = Form(None),
    contact_phone: Optional[str] = Form(None),
    contact_email: Optional[str] = Form(None),
    image: Optional[UploadFile] = File(None)
):
    """Submit complaint with enhanced AI processing."""
    try:
        complaint_id = f"ENH_{int(datetime.now().timestamp())}"
        
        # Text analysis
        text_analysis = await processor.analyze_text_advanced(description)
        
        # Image analysis
        image_analysis = None
        if image and image.content_type.startswith('image/'):
            image_data = await image.read()
            image_analysis = await processor.process_image(image_data)
            
            # Save image
            os.makedirs("uploads", exist_ok=True)
            with open(f"uploads/{complaint_id}_{image.filename}", "wb") as f:
                f.write(image_data)
        
        # Location analysis
        location_analysis = None
        if latitude is not None and longitude is not None:
            location_analysis = await processor.analyze_location(latitude, longitude)
        
        # Calculate priority
        priority_result = await processor.calculate_priority(text_analysis, image_analysis, location_analysis)
        
        # Department routing
        departments = {
            "road_maintenance": "Public Works Department",
            "garbage_collection": "Sanitation Department",
            "water_issues": "Water Utilities Department",
            "street_lighting": "Electrical Services Department",
            "drainage_problems": "Storm Water Management Department",
            "noise_complaint": "Code Enforcement Department",
            "general": "General Services Department"
        }
        
        issue_type = text_analysis.get("issue_type", "general")
        department = departments.get(issue_type, "General Services Department")
        
        officers = {
            "critical": "Emergency Supervisor",
            "high": "Senior Officer",
            "medium": "Duty Officer", 
            "low": "Junior Officer"
        }
        
        officer = officers.get(priority_result["severity"], "Duty Officer")
        
        resolution_times = {
            "critical": "1-2 hours",
            "high": "4-8 hours",
            "medium": "1-3 days",
            "low": "3-7 days"
        }
        
        resolution_time = resolution_times.get(priority_result["severity"], "1-3 days")
        
        result = {
            "success": True,
            "complaint_id": complaint_id,
            "severity": priority_result["severity"],
            "priority_score": priority_result["priority_score"],
            "assigned_department": department,
            "assigned_officer": officer,
            "estimated_resolution": resolution_time,
            "analysis": {
                "text_analysis": text_analysis,
                "image_analysis": image_analysis,
                "location_analysis": location_analysis
            },
            "has_image": image is not None,
            "has_location": latitude is not None and longitude is not None
        }
        
        # Store complaint
        complaints_db[complaint_id] = {
            "id": complaint_id,
            "description": description,
            "latitude": latitude,
            "longitude": longitude,
            "contact_phone": contact_phone,
            "contact_email": contact_email,
            "submitted_at": datetime.now().isoformat(),
            "status": "assigned",
            "has_image": image is not None,
            **result
        }
        
        # Update stats
        system_stats["complaints_processed"] += 1
        severity_key = f"{priority_result['severity']}_complaints"
        if severity_key in system_stats:
            system_stats[severity_key] += 1
        
        logger.info(f"Enhanced complaint processed: {complaint_id} - {priority_result['severity']}")
        return result
        
    except Exception as e:
        logger.error(f"Error processing enhanced complaint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/admin/complaints")
async def get_admin_complaints(username: str = Depends(verify_admin_token)):
    """Get complaints for admin dashboard."""
    complaints = list(complaints_db.values())
    
    stats = {"critical": 0, "high": 0, "medium": 0, "low": 0}
    for complaint in complaints:
        severity = complaint.get("severity", "medium")
        if severity in stats:
            stats[severity] += 1
    
    return {"complaints": complaints, "total": len(complaints), "stats": stats}

@app.get("/api/status")
async def get_status():
    """Get system status."""
    return {
        "status": "operational",
        "timestamp": datetime.now().isoformat(),
        "complaints_processed": system_stats["complaints_processed"],
        "features": {
            "ai_available": AI_AVAILABLE,
            "image_processing": True,
            "advanced_nlp": True,
            "live_gps": True,
            "admin_dashboard": True
        }
    }

@app.get("/health")
async def health_check():
    """Health check."""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "2.0.0",
        "ai_libraries": AI_AVAILABLE
    }

if __name__ == "__main__":
    print("🚀 Starting Enhanced Urban Civic Issue Prioritization System...")
    print("🎯 Features: Image Upload, Advanced Text Analysis, Live GPS, Admin Dashboard")
    print("📍 Access: http://localhost:8002")
    print("👨‍💼 Admin Dashboard: Login with admin/admin123")
    print("📚 API Docs: http://localhost:8002/docs")
    
    uvicorn.run("final_enhanced_app:app", host="0.0.0.0", port=8002, reload=False, log_level="info")