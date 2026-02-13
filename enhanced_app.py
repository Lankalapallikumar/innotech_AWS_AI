#!/usr/bin/env python3
"""
Enhanced Urban Civic Issue Prioritization System
Features: Deep Learning, Image Processing, Advanced NLP, Live GPS, Admin Dashboard
"""

import asyncio
import base64
import json
import logging
import os
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
import uvicorn

from ai_processor import EnhancedAIProcessor

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Pydantic models
class ComplaintSubmission(BaseModel):
    description: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    issue_type: Optional[str] = None

class AdminLogin(BaseModel):
    username: str
    password: str

class ComplaintUpdate(BaseModel):
    status: str
    notes: Optional[str] = None
    assigned_officer: Optional[str] = None

# Mock database and authentication
complaints_db = {}
admin_users = {"admin": "admin123", "supervisor": "super123", "manager": "manager123"}
active_sessions = {}
system_stats = {
    "complaints_processed": 0, "services_online": 10, "total_services": 10,
    "avg_processing_time": 2.5, "critical_complaints": 0, "high_complaints": 0,
    "medium_complaints": 0, "low_complaints": 0
}

# Initialize AI processor
processor = EnhancedAIProcessor()

# FastAPI setup
app = FastAPI(
    title="Enhanced Urban Civic Issue Prioritization System",
    description="AI-powered municipal complaint processing with deep learning",
    version="2.0.0"
)

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

# Security
security = HTTPBearer()

def verify_admin_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Verify admin authentication token."""
    token = credentials.credentials
    if token not in active_sessions:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    
    session = active_sessions[token]
    if datetime.now() > session["expires"]:
        del active_sessions[token]
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    
    return session["username"]

@app.get("/", response_class=HTMLResponse)
async def home():
    """Enhanced web interface with image upload and live GPS."""
    html_content = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Enhanced Urban Civic Issue System</title>
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body { 
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                min-height: 100vh; padding: 20px;
            }
            .container { 
                max-width: 1400px; margin: 0 auto; background: white; 
                border-radius: 15px; box-shadow: 0 20px 40px rgba(0,0,0,0.1); overflow: hidden;
            }
            .header { 
                background: linear-gradient(135deg, #2c3e50 0%, #34495e 100%);
                color: white; padding: 30px; text-align: center;
            }
            .header h1 { font-size: 2.5em; margin-bottom: 10px; }
            .header p { font-size: 1.2em; opacity: 0.9; }
            .main-content { padding: 40px; }
            .tabs { display: flex; margin-bottom: 30px; border-bottom: 2px solid #eee; }
            .tab { 
                padding: 15px 30px; cursor: pointer; border-bottom: 3px solid transparent;
                font-weight: 600; transition: all 0.3s;
            }
            .tab.active { border-bottom-color: #667eea; color: #667eea; }
            .tab-content { display: none; }
            .tab-content.active { display: block; }
            .stats-grid { 
                display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); 
                gap: 20px; margin-bottom: 30px;
            }
            .stat-card { 
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white; padding: 20px; border-radius: 10px; text-align: center;
            }
            .stat-number { font-size: 2em; font-weight: bold; }
            .stat-label { opacity: 0.9; margin-top: 5px; }
            .form-section { 
                background: #f8f9fa; padding: 30px; border-radius: 10px; 
                margin-bottom: 30px; border-left: 5px solid #667eea;
            }
            .form-group { margin-bottom: 20px; }
            .form-group label { 
                display: block; margin-bottom: 8px; font-weight: 600; color: #2c3e50;
            }
            .form-group input, .form-group textarea, .form-group select { 
                width: 100%; padding: 12px; border: 2px solid #e9ecef; 
                border-radius: 8px; font-size: 16px; transition: border-color 0.3s;
            }
            .form-group input:focus, .form-group textarea:focus, .form-group select:focus { 
                outline: none; border-color: #667eea;
            }
            .form-group textarea { height: 120px; resize: vertical; }
            .form-row { display: flex; gap: 20px; }
            .form-row .form-group { flex: 1; }
            .file-upload { 
                border: 2px dashed #667eea; padding: 20px; text-align: center; 
                border-radius: 8px; cursor: pointer; transition: all 0.3s;
            }
            .file-upload:hover { background: #f0f4ff; }
            .file-upload.dragover { background: #e6f0ff; border-color: #4a90e2; }
            .gps-button { 
                background: #28a745; color: white; padding: 12px 20px; 
                border: none; border-radius: 8px; cursor: pointer; font-weight: 600;
            }
            .gps-button:hover { background: #218838; }
            .gps-button:disabled { background: #6c757d; cursor: not-allowed; }
            .submit-btn { 
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white; padding: 15px 40px; border: none; border-radius: 8px; 
                font-size: 18px; font-weight: 600; cursor: pointer; transition: transform 0.2s; width: 100%;
            }
            .submit-btn:hover { transform: translateY(-2px); }
            .submit-btn:disabled { opacity: 0.6; cursor: not-allowed; transform: none; }
            .result-section { 
                margin-top: 30px; padding: 30px; background: #e8f5e8; 
                border-radius: 10px; border-left: 5px solid #28a745; display: none;
            }
            .result-section.error { background: #f8e8e8; border-left-color: #dc3545; }
            .result-header { font-size: 1.5em; font-weight: 600; margin-bottom: 20px; color: #2c3e50; }
            .result-grid { 
                display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); 
                gap: 20px; margin-bottom: 20px;
            }
            .result-item { 
                background: white; padding: 15px; border-radius: 8px; 
                box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            }
            .result-item strong { color: #2c3e50; }
            .loading { text-align: center; padding: 20px; display: none; }
            .loading-spinner { 
                border: 4px solid #f3f3f3; border-top: 4px solid #667eea; 
                border-radius: 50%; width: 40px; height: 40px; 
                animation: spin 1s linear infinite; margin: 0 auto 15px;
            }
            @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }
            .admin-section { background: #fff3cd; padding: 20px; border-radius: 10px; margin-bottom: 20px; }
            .complaints-table { width: 100%; border-collapse: collapse; margin-top: 20px; }
            .complaints-table th, .complaints-table td { 
                padding: 12px; text-align: left; border-bottom: 1px solid #ddd;
            }
            .complaints-table th { background: #f8f9fa; font-weight: 600; }
            .status-badge { 
                padding: 4px 8px; border-radius: 4px; font-size: 12px; font-weight: 600;
            }
            .status-assigned { background: #cce5ff; color: #0066cc; }
            .status-in-progress { background: #fff3cd; color: #856404; }
            .status-resolved { background: #d4edda; color: #155724; }
            .severity-critical { color: #dc3545; font-weight: bold; }
            .severity-high { color: #fd7e14; font-weight: bold; }
            .severity-medium { color: #ffc107; font-weight: bold; }
            .severity-low { color: #28a745; font-weight: bold; }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>🏛️ Enhanced Urban Civic Issue System</h1>
                <p>AI-powered complaint processing with deep learning, image analysis, and live GPS</p>
            </div>
            
            <div class="main-content">
                <div class="tabs">
                    <div class="tab active" onclick="showTab('citizen')">🏠 Citizen Portal</div>
                    <div class="tab" onclick="showTab('admin')">👨‍💼 Administrator Dashboard</div>
                </div>
                
                <!-- Citizen Portal -->
                <div id="citizen-tab" class="tab-content active">
                    <div class="stats-grid">
                        <div class="stat-card">
                            <div class="stat-number" id="complaintsProcessed">0</div>
                            <div class="stat-label">Complaints Processed</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-number">🤖 AI</div>
                            <div class="stat-label">Deep Learning Enabled</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-number">📸 CV</div>
                            <div class="stat-label">Image Analysis</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-number">🌍 GPS</div>
                            <div class="stat-label">Live Location</div>
                        </div>
                    </div>

                    <div class="form-section">
                        <h2>Submit Enhanced Complaint</h2>
                        <form id="enhancedComplaintForm" enctype="multipart/form-data">
                            <div class="form-group">
                                <label for="description">Describe the Issue *</label>
                                <textarea id="description" name="description" required 
                                    placeholder="Provide detailed description. Our AI will analyze urgency, sentiment, and issue type automatically..."></textarea>
                            </div>
                            
                            <div class="form-group">
                                <label for="imageUpload">Upload Image (Optional)</label>
                                <div class="file-upload" id="fileUpload">
                                    <input type="file" id="imageUpload" name="image" accept="image/*" style="display: none;">
                                    <div id="uploadText">
                                        📸 Click or drag image here<br>
                                        <small>AI will analyze damage level and issue type</small>
                                    </div>
                                    <div id="imagePreview" style="display: none;"></div>
                                </div>
                            </div>
                            
                            <div class="form-row">
                                <div class="form-group">
                                    <label for="latitude">Location</label>
                                    <div style="display: flex; gap: 10px;">
                                        <input type="number" id="latitude" name="latitude" step="any" placeholder="Latitude" style="flex: 1;">
                                        <input type="number" id="longitude" name="longitude" step="any" placeholder="Longitude" style="flex: 1;">
                                        <button type="button" class="gps-button" onclick="getCurrentLocation()">📍 Get GPS</button>
                                    </div>
                                    <small>AI will assess location risk and route to appropriate department</small>
                                </div>
                            </div>
                            
                            <div class="form-row">
                                <div class="form-group">
                                    <label for="contactPhone">Phone (Optional)</label>
                                    <input type="tel" id="contactPhone" name="contact_phone" placeholder="+1234567890">
                                </div>
                                <div class="form-group">
                                    <label for="contactEmail">Email (Optional)</label>
                                    <input type="email" id="contactEmail" name="contact_email" placeholder="citizen@example.com">
                                </div>
                            </div>
                            
                            <button type="submit" class="submit-btn">🚀 Process with AI</button>
                        </form>
                    </div>
                    
                    <div class="loading" id="loading">
                        <div class="loading-spinner"></div>
                        <p>Processing with deep learning AI...</p>
                        <small>Analyzing text sentiment, image content, and location risk</small>
                    </div>
                    
                    <div class="result-section" id="resultSection">
                        <div class="result-header" id="resultHeader">AI Analysis Complete!</div>
                        <div class="result-grid" id="resultGrid"></div>
                        <div id="nextSteps"></div>
                    </div>
                </div>
                
                <!-- Administrator Dashboard -->
                <div id="admin-tab" class="tab-content">
                    <div class="admin-section">
                        <h2>Administrator Login</h2>
                        <div id="adminLogin">
                            <div class="form-row">
                                <div class="form-group">
                                    <input type="text" id="adminUsername" placeholder="Username">
                                </div>
                                <div class="form-group">
                                    <input type="password" id="adminPassword" placeholder="Password">
                                </div>
                                <div class="form-group">
                                    <button onclick="adminLogin()" class="submit-btn">Login</button>
                                </div>
                            </div>
                            <small>Demo credentials: admin/admin123, supervisor/super123, manager/manager123</small>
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
                                    <div class="stat-number" id="avgProcessingTime">2.5s</div>
                                    <div class="stat-label">Avg Processing Time</div>
                                </div>
                            </div>
                            
                            <table class="complaints-table" id="complaintsTable">
                                <thead>
                                    <tr>
                                        <th>ID</th>
                                        <th>Description</th>
                                        <th>Severity</th>
                                        <th>Department</th>
                                        <th>Officer</th>
                                        <th>Status</th>
                                        <th>Submitted</th>
                                        <th>Actions</th>
                                    </tr>
                                </thead>
                                <tbody id="complaintsTableBody">
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>
            </div>
        </div>

        <script>
            let adminToken = null;
            
            // Tab switching
            function showTab(tabName) {
                document.querySelectorAll('.tab').forEach(tab => tab.classList.remove('active'));
                document.querySelectorAll('.tab-content').forEach(content => content.classList.remove('active'));
                
                document.querySelector(`[onclick="showTab('${tabName}')"]`).classList.add('active');
                document.getElementById(`${tabName}-tab`).classList.add('active');
                
                if (tabName === 'admin' && adminToken) {
                    loadAdminData();
                }
            }
            
            // File upload handling
            document.getElementById('fileUpload').addEventListener('click', () => {
                document.getElementById('imageUpload').click();
            });
            
            document.getElementById('imageUpload').addEventListener('change', function(e) {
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
            
            // GPS location
            function getCurrentLocation() {
                const button = document.querySelector('.gps-button');
                button.disabled = true;
                button.textContent = '📍 Getting GPS...';
                
                if (navigator.geolocation) {
                    navigator.geolocation.getCurrentPosition(
                        function(position) {
                            document.getElementById('latitude').value = position.coords.latitude.toFixed(6);
                            document.getElementById('longitude').value = position.coords.longitude.toFixed(6);
                            button.disabled = false;
                            button.textContent = '✅ GPS Located';
                            setTimeout(() => {
                                button.textContent = '📍 Get GPS';
                            }, 2000);
                        },
                        function(error) {
                            alert('Error getting location: ' + error.message);
                            button.disabled = false;
                            button.textContent = '❌ GPS Failed';
                            setTimeout(() => {
                                button.textContent = '📍 Get GPS';
                            }, 2000);
                        }
                    );
                } else {
                    alert('Geolocation is not supported by this browser.');
                    button.disabled = false;
                    button.textContent = '📍 Get GPS';
                }
            }
            
            // Enhanced form submission
            document.getElementById('enhancedComplaintForm').addEventListener('submit', async function(e) {
                e.preventDefault();
                
                const formData = new FormData(e.target);
                
                document.getElementById('loading').style.display = 'block';
                document.getElementById('resultSection').style.display = 'none';
                
                try {
                    const response = await fetch('/api/complaints/advanced', {
                        method: 'POST',
                        body: formData
                    });
                    
                    const result = await response.json();
                    
                    document.getElementById('loading').style.display = 'none';
                    
                    if (result.success) {
                        displayEnhancedResult(result);
                        updateStats();
                    } else {
                        displayError(result.error || 'Processing failed');
                    }
                } catch (error) {
                    document.getElementById('loading').style.display = 'none';
                    displayError('Network error: ' + error.message);
                }
            });
            
            function displayEnhancedResult(result) {
                const resultSection = document.getElementById('resultSection');
                const resultGrid = document.getElementById('resultGrid');
                const nextSteps = document.getElementById('nextSteps');
                
                resultSection.className = 'result-section';
                resultSection.style.display = 'block';
                
                const analysis = result.analysis_summary;
                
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
                        Issue: ${analysis.text_analysis.issue_type}<br>
                        Sentiment: ${analysis.text_analysis.sentiment}<br>
                        Urgency: ${analysis.text_analysis.urgency_level}
                    </div>
                    ${analysis.image_analysis ? `
                    <div class="result-item">
                        <strong>Image Analysis:</strong><br>
                        Type: ${analysis.image_analysis.issue_type}<br>
                        Damage: ${analysis.image_analysis.damage_level}<br>
                        Quality: ${(analysis.image_analysis.quality_score * 100).toFixed(0)}%
                    </div>` : ''}
                    ${analysis.location_analysis ? `
                    <div class="result-item">
                        <strong>Location Analysis:</strong><br>
                        Risk: ${analysis.location_analysis.risk_level}<br>
                        Area: ${analysis.location_analysis.area_type}<br>
                        Density: ${analysis.location_analysis.population_density}
                    </div>` : ''}
                    <div class="result-item">
                        <strong>Resolution Time:</strong><br>${result.estimated_resolution}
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
                resultSection.className = 'result-section error';
                resultSection.style.display = 'block';
                
                document.getElementById('resultHeader').textContent = 'Processing Error';
                document.getElementById('resultGrid').innerHTML = `
                    <div class="result-item"><strong>Error:</strong><br>${error}</div>
                `;
                document.getElementById('nextSteps').innerHTML = '';
            }
            
            // Admin functions
            async function adminLogin() {
                const username = document.getElementById('adminUsername').value;
                const password = document.getElementById('adminPassword').value;
                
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
                    
                    // Update stats
                    document.getElementById('totalComplaints').textContent = data.total;
                    document.getElementById('criticalCount').textContent = data.stats.critical || 0;
                    document.getElementById('highCount').textContent = data.stats.high || 0;
                    
                    // Update table
                    const tbody = document.getElementById('complaintsTableBody');
                    tbody.innerHTML = data.complaints.map(complaint => `
                        <tr>
                            <td>${complaint.id}</td>
                            <td>${complaint.description.substring(0, 50)}...</td>
                            <td><span class="severity-${complaint.severity}">${complaint.severity.toUpperCase()}</span></td>
                            <td>${complaint.assigned_department}</td>
                            <td>${complaint.assigned_officer}</td>
                            <td><span class="status-${complaint.status}">${complaint.status}</span></td>
                            <td>${new Date(complaint.submitted_at).toLocaleDateString()}</td>
                            <td><button onclick="viewComplaint('${complaint.id}')">View</button></td>
                        </tr>
                    `).join('');
                    
                } catch (error) {
                    console.error('Error loading admin data:', error);
                }
            }
            
            function viewComplaint(id) {
                alert(`Viewing complaint ${id} - Full details would be shown in a modal`);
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
            
            // Load initial stats
            updateStats();
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)

@app.post("/api/admin/login")
async def admin_login(login_data: AdminLogin):
    """Admin login endpoint."""
    username = login_data.username
    password = login_data.password
    
    if username not in admin_users or admin_users[username] != password:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    
    token = str(uuid.uuid4())
    active_sessions[token] = {
        "username": username,
        "created": datetime.now(),
        "expires": datetime.now() + timedelta(hours=8)
    }
    
    return {"success": True, "token": token, "username": username, "expires": active_sessions[token]["expires"].isoformat()}

@app.post("/api/complaints/advanced")
async def submit_complaint_advanced(
    description: str = Form(...),
    latitude: Optional[float] = Form(None),
    longitude: Optional[float] = Form(None),
    contact_phone: Optional[str] = Form(None),
    contact_email: Optional[str] = Form(None),
    issue_type: Optional[str] = Form(None),
    image: Optional[UploadFile] = File(None)
):
    """Submit complaint with advanced AI processing."""
    try:
        complaint_id = f"ADV_{int(datetime.now().timestamp())}"
        
        # Process text with advanced NLP
        text_analysis = await processor.process_text_advanced(description)
        
        # Process image if provided
        image_analysis = None
        if image and image.content_type.startswith('image/'):
            image_data = await image.read()
            image_analysis = await processor.process_image(image_data)
            
            # Save image
            os.makedirs("uploads", exist_ok=True)
            image_path = f"uploads/{complaint_id}_{image.filename}"
            with open(image_path, "wb") as f:
                f.write(image_data)
        
        # Process location if provided
        location_analysis = None
        if latitude is not None and longitude is not None:
            location_analysis = await processor.analyze_location_advanced(latitude, longitude)
        
        # Calculate final priority
        final_analysis = await processor.calculate_final_priority(text_analysis, image_analysis, location_analysis)
        
        # Route complaint
        routing = await processor.route_complaint_advanced(final_analysis)
        
        # Create result
        result = {
            "success": True,
            "complaint_id": complaint_id,
            "severity": final_analysis["severity"],
            "priority_score": final_analysis["priority_score"],
            "assigned_department": routing["department"],
            "assigned_officer": routing["officer"],
            "estimated_resolution": routing["resolution_time"],
            "analysis_summary": {
                "text_analysis": text_analysis,
                "image_analysis": image_analysis,
                "location_analysis": location_analysis,
                "final_analysis": final_analysis
            },
            "next_steps": routing["next_steps"],
            "processing_time": "Advanced AI processing completed",
            "has_image": image is not None,
            "has_location": latitude is not None and longitude is not None
        }
        
        # Store in database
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
            "image_filename": image.filename if image else None,
            **result
        }
        
        # Update statistics
        system_stats["complaints_processed"] += 1
        severity_key = f"{final_analysis['severity']}_complaints"
        if severity_key in system_stats:
            system_stats[severity_key] += 1
        
        logger.info(f"Advanced complaint processed: {complaint_id} - {final_analysis['severity']}")
        return result
        
    except Exception as e:
        logger.error(f"Error processing advanced complaint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/admin/complaints")
async def get_admin_complaints(username: str = Depends(verify_admin_token)):
    """Get all complaints for admin dashboard."""
    complaints = list(complaints_db.values())
    
    # Calculate stats
    stats = {"critical": 0, "high": 0, "medium": 0, "low": 0}
    for complaint in complaints:
        severity = complaint.get("severity", "medium")
        if severity in stats:
            stats[severity] += 1
    
    return {
        "complaints": complaints,
        "total": len(complaints),
        "stats": stats
    }

@app.get("/api/status")
async def get_system_status():
    """Get system status."""
    return {
        "status": "operational",
        "timestamp": datetime.now().isoformat(),
        "services_online": system_stats["services_online"],
        "total_services": system_stats["total_services"],
        "complaints_processed": system_stats["complaints_processed"],
        "avg_processing_time": system_stats["avg_processing_time"]
    }

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "2.0.0",
        "features": {
            "deep_learning": True,
            "image_processing": True,
            "advanced_nlp": True,
            "live_gps": True,
            "admin_dashboard": True
        }
    }

if __name__ == "__main__":
    print("🚀 Starting Enhanced Urban Civic Issue Prioritization System...")
    print("🎯 Features: Deep Learning, Image Processing, Advanced NLP, Live GPS, Admin Dashboard")
    print("📍 Access: http://localhost:8001")
    print("👨‍💼 Admin Dashboard: http://localhost:8001 (Admin tab)")
    print("📚 API Docs: http://localhost:8001/docs")
    
    uvicorn.run("enhanced_app:app", host="0.0.0.0", port=8001, reload=False, log_level="info")