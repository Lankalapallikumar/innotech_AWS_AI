"""
Voice Processing Service for the Urban Civic Issue Prioritization System.
Converts speech to text and extracts urgency indicators.
"""

import logging
import os
import re
from contextlib import asynccontextmanager
from datetime import datetime
from typing import List, Optional, Dict, Set, Tuple
from pathlib import Path
import asyncio
from concurrent.futures import ThreadPoolExecutor

import uvicorn
from fastapi import FastAPI, HTTPException, status, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from shared.config import get_settings
from shared.database import check_database_health_async
from shared.models.base import BaseResponse, HealthCheckResponse
from shared.models.analysis import (
    VoiceAnalysisResult,
    UrgencyLevel,
    AudioQuality,
)
from shared.redis_client import get_redis_client
from shared.validation import FileValidator

# Try to import speech processing libraries
try:
    import speech_recognition as sr
    SPEECH_RECOGNITION_AVAILABLE = True
except ImportError:
    SPEECH_RECOGNITION_AVAILABLE = False

try:
    import librosa
    import numpy as np
    LIBROSA_AVAILABLE = True
except ImportError:
    LIBROSA_AVAILABLE = False

try:
    from textblob import TextBlob
    TEXTBLOB_AVAILABLE = True
except ImportError:
    TEXTBLOB_AVAILABLE = False

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

settings = get_settings()
redis_client = get_redis_client()

# Global variables
voice_processor = None
executor = ThreadPoolExecutor(max_workers=4)

settings = get_settings()
redis_client = get_redis_client()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    global processing_engine
    
    logger.info("Starting Voice Processing Service...")
    
    # Initialize processing engine
    processing_engine = VoiceProcessingEngine()
    
    # Create temp directory for audio processing
    os.makedirs(settings.upload.temp_path, exist_ok=True)
    
    try:
        db_healthy = await check_database_health_async()
        redis_healthy = await redis_client.ping_async()
        
        if not db_healthy:
            logger.error("Database connection failed")
        if not redis_healthy:
            logger.error("Redis connection failed")
            
        logger.info("Voice Processing Service started successfully")
    except Exception as e:
        logger.error(f"Failed to start service: {e}")
    
    yield
    
    logger.info("Shutting down Voice Processing Service...")
    await redis_client.close_async_client()
    executor.shutdown(wait=True)


app = FastAPI(
    title="Voice Processing Service",
    description="Converts speech to text and extracts urgency indicators",
    version=settings.service_version,
    lifespan=lifespan,
)

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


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
    
    # Check speech processing capabilities
    dependencies["speech_recognition"] = "available" if SPEECH_RECOGNITION_AVAILABLE else "not_available"
    dependencies["librosa"] = "available" if LIBROSA_AVAILABLE else "not_available"
    dependencies["textblob"] = "available" if TEXTBLOB_AVAILABLE else "not_available"
    dependencies["voice_processor"] = "mock_available" if processing_engine else "not_loaded"
    
    overall_healthy = all(status in ["healthy", "not_implemented"] for status in dependencies.values())
    
    return HealthCheckResponse(
        status="healthy" if overall_healthy else "unhealthy",
        timestamp=datetime.now(),
        version=settings.service_version,
        dependencies=dependencies,
    )


@app.get("/")
async def root():
    return {"service": "Voice Processing Service", "version": settings.service_version, "status": "running"}


@app.post("/process", response_model=VoiceAnalysisResult)
async def process_voice(
    audio: UploadFile = File(...),
    complaint_id: Optional[str] = Form(None)
):
    """Process voice recording for transcription and urgency detection."""
    try:
        if not processing_engine:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Voice processing engine not initialized"
            )
        
        # Validate file
        if not audio.content_type or not audio.content_type.startswith("audio/"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File must be an audio file"
            )
        
        # Save uploaded file temporarily
        temp_filename = f"temp_audio_{datetime.now().timestamp()}_{audio.filename}"
        temp_path = os.path.join(settings.upload.temp_path, temp_filename)
        
        try:
            with open(temp_path, "wb") as buffer:
                content = await audio.read()
                buffer.write(content)
            
            # Validate file using our validator
            validation_result = FileValidator.validate_audio_file(temp_path)
            if not validation_result.valid:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Audio validation failed: {'; '.join(validation_result.errors)}"
                )
            
            # Process audio
            result = await processing_engine.process_audio(temp_path)
            
            # Cache result if complaint_id provided
            if complaint_id:
                await redis_client.cache_set_async(
                    f"voice_analysis:{complaint_id}",
                    result.dict(),
                    expire=3600  # 1 hour
                )
            
            logger.info(f"Voice processing completed: {result.urgency_level.value} urgency with confidence {result.confidence:.2f}")
            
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
        logger.error(f"Error processing voice: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during voice processing"
        )


@app.get("/process/cached/{complaint_id}")
async def get_cached_voice_analysis(complaint_id: str):
    """Get cached voice analysis results for a complaint."""
    try:
        result = await redis_client.cache_get_async(f"voice_analysis:{complaint_id}")
        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No cached voice analysis found for this complaint"
            )
        
        return BaseResponse(
            success=True,
            message="Cached voice analysis retrieved",
            data=result
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving cached voice analysis: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@app.post("/transcribe")
async def transcribe_only(
    audio: UploadFile = File(...)
):
    """Transcribe audio without urgency analysis (for testing)."""
    try:
        if not processing_engine:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Voice processing engine not initialized"
            )
        
        # Validate file
        if not audio.content_type or not audio.content_type.startswith("audio/"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File must be an audio file"
            )
        
        # Save uploaded file temporarily
        temp_filename = f"temp_transcribe_{datetime.now().timestamp()}_{audio.filename}"
        temp_path = os.path.join(settings.upload.temp_path, temp_filename)
        
        try:
            with open(temp_path, "wb") as buffer:
                content = await audio.read()
                buffer.write(content)
            
            # Just do transcription
            transcription, language, confidence, quality = processing_engine.processor.transcribe_audio(temp_path)
            
            return BaseResponse(
                success=True,
                message="Transcription completed",
                data={
                    "transcription": transcription,
                    "language": language,
                    "confidence": confidence,
                    "audio_quality": quality.value
                }
            )
            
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
        logger.error(f"Error transcribing audio: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during transcription"
        )


@app.get("/urgency/keywords")
async def get_urgency_keywords():
    """Get the urgency keywords used for analysis."""
    if not processing_engine:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Voice processing engine not initialized"
        )
    
    detector = processing_engine.processor.urgency_detector
    
    return BaseResponse(
        success=True,
        message="Urgency keywords retrieved",
        data={
            "high_urgency": list(detector.high_urgency_keywords),
            "medium_urgency": list(detector.medium_urgency_keywords),
            "low_urgency": list(detector.low_urgency_keywords),
            "urgency_phrases": detector.urgency_phrases,
            "supported_languages": processing_engine.processor.supported_languages
        }
    )


@app.get("/capabilities")
async def get_capabilities():
    """Get voice processing capabilities and status."""
    return BaseResponse(
        success=True,
        message="Capabilities retrieved",
        data={
            "available_features": {
                "transcription": True,
                "urgency_detection": True,
                "sentiment_analysis": TEXTBLOB_AVAILABLE,
                "audio_quality_assessment": LIBROSA_AVAILABLE,
                "multi_language": False  # Mock processor only supports English well
            },
            "supported_formats": ["mp3", "wav", "m4a", "ogg", "webm"],
            "supported_languages": ["en", "es", "fr", "de", "it"] if processing_engine else [],
            "limits": {
                "max_file_size_mb": 50,
                "max_duration_minutes": 5,
                "min_confidence": 0.6
            },
            "dependencies": {
                "speech_recognition": SPEECH_RECOGNITION_AVAILABLE,
                "librosa": LIBROSA_AVAILABLE,
                "textblob": TEXTBLOB_AVAILABLE
            }
        }
    )


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8003, reload=settings.debug, log_level=settings.monitoring.log_level.lower())