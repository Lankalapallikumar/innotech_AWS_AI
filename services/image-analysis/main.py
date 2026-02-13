"""
Image Analysis Service for the Urban Civic Issue Prioritization System.
Processes images using computer vision models for issue classification.
"""

import logging
import os
from contextlib import asynccontextmanager
from datetime import datetime
from typing import List, Optional, Dict, Any
from pathlib import Path
import asyncio
from concurrent.futures import ThreadPoolExecutor

import uvicorn
from fastapi import FastAPI, HTTPException, status, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from shared.config import get_settings
from shared.database import check_database_health_async
from shared.models.base import BaseResponse, HealthCheckResponse
from shared.models.analysis import (
    ImageAnalysisResult,
    IssueType,
    DamageLevel,
    Classification,
    BoundingBox,
)
from shared.redis_client import get_redis_client
from shared.validation import FileValidator

# Try to import ML libraries
try:
    import torch
    import torchvision.transforms as transforms
    from PIL import Image
    import numpy as np
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    logger.warning("PyTorch not available - using mock classification")

try:
    import cv2
    OPENCV_AVAILABLE = True
except ImportError:
    OPENCV_AVAILABLE = False
    logger.warning("OpenCV not available - limited image processing")

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

settings = get_settings()
redis_client = get_redis_client()

# Global variables for ML models
image_classifier = None
damage_assessor = None
quality_checker = None
executor = ThreadPoolExecutor(max_workers=4)

settings = get_settings()
redis_client = get_redis_client()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    global analysis_engine
    
    logger.info("Starting Image Analysis Service...")
    
    # Initialize analysis engine
    analysis_engine = ImageAnalysisEngine()
    
    # Create temp directory for image processing
    os.makedirs(settings.upload.temp_path, exist_ok=True)
    
    try:
        db_healthy = await check_database_health_async()
        redis_healthy = await redis_client.ping_async()
        
        if not db_healthy:
            logger.error("Database connection failed")
        if not redis_healthy:
            logger.error("Redis connection failed")
            
        logger.info("Image Analysis Service started successfully")
    except Exception as e:
        logger.error(f"Failed to start service: {e}")
    
    yield
    
    logger.info("Shutting down Image Analysis Service...")
    await redis_client.close_async_client()
    executor.shutdown(wait=True)


app = FastAPI(
    title="Image Analysis Service",
    description="Processes images using computer vision models for issue classification",
    version=settings.service_version,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthCheckResponse)
async def health_check():
    """Health check endpoint."""
    dependencies = {}
    
    try:
        db_healthy = await check_database_health_async()
        dependencies["database"] = "healthy" if db_healthy else "unhealthy"
    except Exception as e:
        dependencies["database"] = f"error: {str(e)}"
    
    try:
        redis_healthy = await redis_client.ping_async()
        dependencies["redis"] = "healthy" if redis_healthy else "unhealthy"
    except Exception as e:
        dependencies["redis"] = f"error: {str(e)}"
    
    # Check ML model availability
    dependencies["ml_models"] = "mock_available" if analysis_engine else "not_loaded"
    dependencies["torch"] = "available" if TORCH_AVAILABLE else "not_available"
    dependencies["opencv"] = "available" if OPENCV_AVAILABLE else "not_available"
    
    overall_healthy = all(
        status in ["healthy", "not_implemented"] for status in dependencies.values()
    )
    
    return HealthCheckResponse(
        status="healthy" if overall_healthy else "unhealthy",
        timestamp=datetime.now(),
        version=settings.service_version,
        dependencies=dependencies,
    )


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": "Image Analysis Service",
        "version": settings.service_version,
        "status": "running",
    }


@app.post("/analyze", response_model=ImageAnalysisResult)
async def analyze_image(
    image: UploadFile = File(...),
    complaint_id: Optional[str] = Form(None)
):
    """Analyze uploaded image for issue classification and damage assessment."""
    try:
        if not analysis_engine:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Analysis engine not initialized"
            )
        
        # Validate file
        if not image.content_type or not image.content_type.startswith("image/"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File must be an image"
            )
        
        # Save uploaded file temporarily
        temp_filename = f"temp_{datetime.now().timestamp()}_{image.filename}"
        temp_path = os.path.join(settings.upload.temp_path, temp_filename)
        
        try:
            with open(temp_path, "wb") as buffer:
                content = await image.read()
                buffer.write(content)
            
            # Validate file using our validator
            validation_result = FileValidator.validate_image_file(temp_path)
            if not validation_result.valid:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Image validation failed: {'; '.join(validation_result.errors)}"
                )
            
            # Perform analysis
            result = await analysis_engine.analyze_image(temp_path)
            
            # Cache result if complaint_id provided
            if complaint_id:
                await redis_client.cache_set_async(
                    f"image_analysis:{complaint_id}",
                    result.dict(),
                    expire=3600  # 1 hour
                )
            
            logger.info(f"Image analysis completed: {result.issue_type.value} with confidence {result.confidence:.2f}")
            
            return result
            
        finally:
            # Clean up temp file
            try:
                if os.path.exists(temp_path):
                    os.remove(temp_path)
            except Exception as e:
                logger.warning(f"Failed to clean up temp file {temp_path}: {e}")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error analyzing image: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during image analysis"
        )


@app.post("/analyze/batch", response_model=List[ImageAnalysisResult])
async def analyze_images_batch(
    images: List[UploadFile] = File(...),
    complaint_id: Optional[str] = Form(None)
):
    """Analyze multiple images in batch."""
    try:
        if not analysis_engine:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Analysis engine not initialized"
            )
        
        if len(images) > 10:  # Limit batch size
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Maximum 10 images allowed per batch"
            )
        
        results = []
        temp_files = []
        
        try:
            # Process each image
            for i, image in enumerate(images):
                if not image.content_type or not image.content_type.startswith("image/"):
                    results.append(ImageAnalysisResult(
                        issue_type=IssueType.ROADS,
                        damage_level=DamageLevel.MEDIUM,
                        confidence=0.0,
                        bounding_boxes=[],
                        alternative_classifications=[],
                        quality_score=0.0,
                        quality_issues=[f"Invalid file type: {image.content_type}"],
                        requires_manual_review=True,
                        analysis_metadata={"error": "Invalid file type"}
                    ))
                    continue
                
                # Save temp file
                temp_filename = f"batch_{datetime.now().timestamp()}_{i}_{image.filename}"
                temp_path = os.path.join(settings.upload.temp_path, temp_filename)
                temp_files.append(temp_path)
                
                with open(temp_path, "wb") as buffer:
                    content = await image.read()
                    buffer.write(content)
                
                # Analyze image
                result = await analysis_engine.analyze_image(temp_path)
                results.append(result)
            
            # Cache batch results if complaint_id provided
            if complaint_id:
                await redis_client.cache_set_async(
                    f"image_analysis_batch:{complaint_id}",
                    [r.dict() for r in results],
                    expire=3600  # 1 hour
                )
            
            logger.info(f"Batch analysis completed for {len(images)} images")
            
            return results
            
        finally:
            # Clean up temp files
            for temp_path in temp_files:
                try:
                    if os.path.exists(temp_path):
                        os.remove(temp_path)
                except Exception as e:
                    logger.warning(f"Failed to clean up temp file {temp_path}: {e}")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in batch image analysis: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during batch image analysis"
        )


@app.get("/analyze/cached/{complaint_id}")
async def get_cached_analysis(complaint_id: str):
    """Get cached image analysis results for a complaint."""
    try:
        # Try single image analysis first
        result = await redis_client.cache_get_async(f"image_analysis:{complaint_id}")
        if result:
            return BaseResponse(
                success=True,
                message="Cached analysis retrieved",
                data=result
            )
        
        # Try batch analysis
        batch_result = await redis_client.cache_get_async(f"image_analysis_batch:{complaint_id}")
        if batch_result:
            return BaseResponse(
                success=True,
                message="Cached batch analysis retrieved",
                data=batch_result
            )
        
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No cached analysis found for this complaint"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving cached analysis: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@app.get("/models/info")
async def get_model_info():
    """Get information about available models and capabilities."""
    return BaseResponse(
        success=True,
        message="Model information retrieved",
        data={
            "available_models": {
                "issue_classifier": "mock_v1.0",
                "damage_assessor": "mock_v1.0",
                "quality_checker": "mock_v1.0"
            },
            "supported_issue_types": [t.value for t in IssueType],
            "supported_damage_levels": [d.value for d in DamageLevel],
            "capabilities": {
                "torch_available": TORCH_AVAILABLE,
                "opencv_available": OPENCV_AVAILABLE,
                "batch_processing": True,
                "quality_assessment": True,
                "bounding_boxes": True,
                "alternative_classifications": True
            },
            "limits": {
                "max_batch_size": 10,
                "min_confidence": 0.5,
                "quality_threshold": 0.6
            }
        }
    )


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8002,
        reload=settings.debug,
        log_level=settings.monitoring.log_level.lower(),
    )