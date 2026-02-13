#!/usr/bin/env python3
"""
Simple deployment script for the Urban Civic Issue Prioritization System.
This script helps deploy the current enhanced app to various platforms.
"""

import os
import subprocess
import sys
from pathlib import Path

def create_heroku_files():
    """Create necessary files for Heroku deployment."""
    print("📝 Creating Heroku deployment files...")
    
    # Create Procfile
    procfile_content = "web: python final_enhanced_app.py"
    with open("Procfile", "w") as f:
        f.write(procfile_content)
    print("✅ Created Procfile")
    
    # Create runtime.txt
    runtime_content = "python-3.11.6"
    with open("runtime.txt", "w") as f:
        f.write(runtime_content)
    print("✅ Created runtime.txt")
    
    # Create app.json for Heroku Button
    app_json = {
        "name": "Urban Civic Issue Prioritization System",
        "description": "AI-powered municipal complaint processing system",
        "repository": "https://github.com/your-username/urban-civic-system",
        "logo": "https://your-domain.com/logo.png",
        "keywords": ["civic", "ai", "municipal", "complaints", "fastapi"],
        "env": {
            "JWT_SECRET_KEY": {
                "description": "Secret key for JWT token generation",
                "generator": "secret"
            },
            "ENCRYPTION_KEY": {
                "description": "32-character encryption key",
                "generator": "secret"
            }
        },
        "formation": {
            "web": {
                "quantity": 1,
                "size": "basic"
            }
        },
        "addons": [
            "heroku-postgresql:mini",
            "heroku-redis:mini"
        ],
        "buildpacks": [
            {
                "url": "heroku/python"
            }
        ]
    }
    
    import json
    with open("app.json", "w") as f:
        json.dump(app_json, f, indent=2)
    print("✅ Created app.json")

def create_railway_files():
    """Create necessary files for Railway deployment."""
    print("📝 Creating Railway deployment files...")
    
    # Create railway.json
    railway_config = {
        "build": {
            "builder": "NIXPACKS"
        },
        "deploy": {
            "startCommand": "python final_enhanced_app.py",
            "healthcheckPath": "/health",
            "healthcheckTimeout": 100,
            "restartPolicyType": "ON_FAILURE",
            "restartPolicyMaxRetries": 10
        }
    }
    
    import json
    with open("railway.json", "w") as f:
        json.dump(railway_config, f, indent=2)
    print("✅ Created railway.json")

def create_render_files():
    """Create necessary files for Render deployment."""
    print("📝 Creating Render deployment files...")
    
    # Create render.yaml
    render_config = """services:
  - type: web
    name: urban-civic-system
    env: python
    buildCommand: pip install -r requirements.txt
    startCommand: python final_enhanced_app.py
    healthCheckPath: /health
    envVars:
      - key: JWT_SECRET_KEY
        generateValue: true
      - key: ENCRYPTION_KEY
        generateValue: true
      - key: DATABASE_URL
        fromDatabase:
          name: civic-db
          property: connectionString
      - key: REDIS_URL
        fromService:
          type: redis
          name: civic-redis
          property: connectionString

databases:
  - name: civic-db
    databaseName: ucips_db
    user: ucips_user

  - name: civic-redis
    type: redis
"""
    
    with open("render.yaml", "w") as f:
        f.write(render_config)
    print("✅ Created render.yaml")

def create_docker_files():
    """Create Docker files for containerized deployment."""
    print("📝 Creating Docker files...")
    
    # Create Dockerfile for the enhanced app
    dockerfile_content = """FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \\
    curl \\
    libpq-dev \\
    gcc \\
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create uploads directory
RUN mkdir -p uploads

# Expose port
EXPOSE 8002

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \\
    CMD curl -f http://localhost:8002/health || exit 1

# Run the application
CMD ["python", "final_enhanced_app.py"]
"""
    
    with open("Dockerfile", "w") as f:
        f.write(dockerfile_content)
    print("✅ Created Dockerfile")
    
    # Create .dockerignore
    dockerignore_content = """__pycache__
*.pyc
*.pyo
*.pyd
.Python
env
pip-log.txt
pip-delete-this-directory.txt
.tox
.coverage
.coverage.*
.cache
nosetests.xml
coverage.xml
*.cover
*.log
.git
.mypy_cache
.pytest_cache
.hypothesis

.DS_Store
.vscode
.idea
*.swp
*.swo

.env
.env.local
.env.*.local

node_modules
npm-debug.log*
yarn-debug.log*
yarn-error.log*
"""
    
    with open(".dockerignore", "w") as f:
        f.write(dockerignore_content)
    print("✅ Created .dockerignore")

def create_env_template():
    """Create environment template file."""
    print("📝 Creating environment template...")
    
    env_template = """# Urban Civic Issue Prioritization System - Environment Configuration

# Application Settings
DEBUG=false
LOG_LEVEL=INFO
SERVICE_VERSION=2.0.0

# Security
JWT_SECRET_KEY=your-super-secret-jwt-key-here-change-this-in-production
ENCRYPTION_KEY=your-32-character-encryption-key!!

# Database Configuration (will be provided by hosting platform)
DATABASE_URL=postgresql://username:password@host:port/database
REDIS_URL=redis://host:port

# File Upload Configuration
MAX_FILE_SIZE=10485760
ALLOWED_IMAGE_TYPES=image/jpeg,image/png,image/webp
ALLOWED_AUDIO_TYPES=audio/wav,audio/mp3,audio/m4a

# AI Configuration
CONFIDENCE_THRESHOLD=0.7
AI_PROCESSING_TIMEOUT=30

# External Services (Optional)
GOOGLE_CLOUD_PROJECT=your-gcp-project
GOOGLE_APPLICATION_CREDENTIALS=/app/credentials/gcp-key.json

# Email Configuration (Optional)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password

# Municipal Integration (Optional)
MUNICIPAL_API_BASE_URL=https://api.municipality.gov
MUNICIPAL_API_KEY=your-municipal-api-key

# Monitoring (Optional)
PROMETHEUS_ENABLED=true
METRICS_PORT=9090
"""
    
    with open(".env.template", "w") as f:
        f.write(env_template)
    print("✅ Created .env.template")

def create_deployment_scripts():
    """Create deployment helper scripts."""
    print("📝 Creating deployment scripts...")
    
    # Heroku deployment script
    heroku_deploy = """#!/bin/bash
# Heroku Deployment Script

echo "🚀 Deploying to Heroku..."

# Check if Heroku CLI is installed
if ! command -v heroku &> /dev/null; then
    echo "❌ Heroku CLI not found. Please install it first:"
    echo "   https://devcenter.heroku.com/articles/heroku-cli"
    exit 1
fi

# Login to Heroku
echo "🔐 Logging in to Heroku..."
heroku login

# Create app (or use existing)
read -p "Enter your Heroku app name: " APP_NAME
heroku create $APP_NAME || echo "App already exists, continuing..."

# Add PostgreSQL addon
heroku addons:create heroku-postgresql:mini -a $APP_NAME

# Add Redis addon
heroku addons:create heroku-redis:mini -a $APP_NAME

# Set environment variables
heroku config:set JWT_SECRET_KEY=$(openssl rand -base64 32) -a $APP_NAME
heroku config:set ENCRYPTION_KEY=$(openssl rand -base64 32 | cut -c1-32) -a $APP_NAME
heroku config:set DEBUG=false -a $APP_NAME
heroku config:set LOG_LEVEL=INFO -a $APP_NAME

# Deploy
git add .
git commit -m "Deploy to Heroku" || echo "No changes to commit"
git push heroku main

# Open app
heroku open -a $APP_NAME

echo "✅ Deployment complete!"
echo "📊 View logs: heroku logs --tail -a $APP_NAME"
echo "⚙️  Manage app: https://dashboard.heroku.com/apps/$APP_NAME"
"""
    
    with open("deploy_heroku.sh", "w") as f:
        f.write(heroku_deploy)
    os.chmod("deploy_heroku.sh", 0o755)
    print("✅ Created deploy_heroku.sh")
    
    # Docker deployment script
    docker_deploy = """#!/bin/bash
# Docker Deployment Script

echo "🐳 Building and running with Docker..."

# Build the image
echo "🔨 Building Docker image..."
docker build -t urban-civic-system .

# Run the container
echo "🚀 Starting container..."
docker run -d \\
  --name urban-civic-system \\
  -p 8002:8002 \\
  -e JWT_SECRET_KEY=$(openssl rand -base64 32) \\
  -e ENCRYPTION_KEY=$(openssl rand -base64 32 | cut -c1-32) \\
  -e DEBUG=false \\
  -v $(pwd)/uploads:/app/uploads \\
  urban-civic-system

echo "✅ Container started!"
echo "🌐 Access your app at: http://localhost:8002"
echo "📊 View logs: docker logs -f urban-civic-system"
echo "🛑 Stop container: docker stop urban-civic-system"
"""
    
    with open("deploy_docker.sh", "w") as f:
        f.write(docker_deploy)
    os.chmod("deploy_docker.sh", 0o755)
    print("✅ Created deploy_docker.sh")

def main():
    """Main deployment preparation function."""
    print("🚀 Urban Civic Issue Prioritization System - Deployment Preparation")
    print("=" * 70)
    
    # Check if we're in the right directory
    if not os.path.exists("final_enhanced_app.py"):
        print("❌ Error: final_enhanced_app.py not found!")
        print("   Please run this script from the project root directory.")
        sys.exit(1)
    
    print("📁 Current directory:", os.getcwd())
    print("✅ Found final_enhanced_app.py")
    print()
    
    # Create deployment files
    create_heroku_files()
    create_railway_files()
    create_render_files()
    create_docker_files()
    create_env_template()
    create_deployment_scripts()
    
    print()
    print("🎉 Deployment files created successfully!")
    print()
    print("📋 Next Steps:")
    print("1. Copy .env.template to .env and configure your settings")
    print("2. Choose your deployment platform:")
    print("   • Heroku: Run ./deploy_heroku.sh")
    print("   • Docker: Run ./deploy_docker.sh")
    print("   • Railway: Push to GitHub and connect to Railway")
    print("   • Render: Push to GitHub and connect to Render")
    print()
    print("🔗 Deployment Guide: See DEPLOYMENT_GUIDE.md for detailed instructions")
    print()
    print("🌐 Your app will be accessible at:")
    print("   • Local Docker: http://localhost:8002")
    print("   • Heroku: https://your-app-name.herokuapp.com")
    print("   • Railway: https://your-app.railway.app")
    print("   • Render: https://your-app.onrender.com")

if __name__ == "__main__":
    main()