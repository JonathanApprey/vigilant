"""
ML Engine Service - FastAPI Wrapper for Open-Vocabulary Detection

This service exposes the OpenVocabularyDetector via a REST API,
enabling the backend orchestrator to request inference on-demand.

Endpoints:
    POST /predict - Run detection on an uploaded image
    GET /health - Service health check
    GET /info - Model and device information
"""

import io
import logging
from typing import List, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, UploadFile, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from PIL import Image

from detector import OpenVocabularyDetector, Detection

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Global detector instance (singleton pattern for model caching)
detector: Optional[OpenVocabularyDetector] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan handler.
    Loads the model on startup, ensuring it's ready before serving requests.
    """
    global detector
    logger.info("Starting ML Engine service...")
    
    detector = OpenVocabularyDetector()
    detector.load_model()
    
    logger.info("ML Engine ready to serve requests")
    yield
    
    logger.info("Shutting down ML Engine service")


# Create FastAPI app
app = FastAPI(
    title="Vigilant ML Engine",
    description="Open-vocabulary object detection powered by OWL-ViT",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Response models
class BBox(BaseModel):
    x1: float = Field(..., description="Left edge (normalized 0-1)")
    y1: float = Field(..., description="Top edge (normalized 0-1)")
    x2: float = Field(..., description="Right edge (normalized 0-1)")
    y2: float = Field(..., description="Bottom edge (normalized 0-1)")


class DetectionResult(BaseModel):
    label: str = Field(..., description="Detected object label")
    confidence: float = Field(..., description="Detection confidence score")
    bbox: BBox = Field(..., description="Bounding box coordinates")


class PredictResponse(BaseModel):
    detections: List[DetectionResult]
    num_detections: int
    processing_time_ms: float


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool


class InfoResponse(BaseModel):
    device: str
    model_id: str
    is_loaded: bool
    confidence_threshold: float
    cuda_device_name: Optional[str] = None
    cuda_memory_allocated: Optional[str] = None


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Check if the service is healthy and model is loaded."""
    return HealthResponse(
        status="healthy" if detector and detector.is_loaded else "degraded",
        model_loaded=detector.is_loaded if detector else False
    )


@app.get("/info", response_model=InfoResponse)
async def get_info():
    """Get model and device information."""
    if not detector:
        raise HTTPException(status_code=503, detail="Model not initialized")
    
    info = detector.get_device_info()
    return InfoResponse(**info)


@app.post("/predict", response_model=PredictResponse)
async def predict(
    image: UploadFile = File(..., description="Image to analyze"),
    queries: str = Form(..., description="Comma-separated text queries")
):
    """
    Run open-vocabulary object detection on an uploaded image.
    
    Args:
        image: Image file (JPEG, PNG, etc.)
        queries: Comma-separated list of text queries (e.g., "person, damaged part, missing screw")
    
    Returns:
        List of detected objects with bounding boxes and confidence scores.
    """
    import time
    
    if not detector or not detector.is_loaded:
        raise HTTPException(status_code=503, detail="Model not ready")
    
    # Parse queries
    text_queries = [q.strip() for q in queries.split(",") if q.strip()]
    if not text_queries:
        raise HTTPException(status_code=400, detail="No valid queries provided")
    
    # Read and validate image
    try:
        contents = await image.read()
        pil_image = Image.open(io.BytesIO(contents)).convert("RGB")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid image: {str(e)}")
    
    # Run inference
    start_time = time.perf_counter()
    try:
        detections = detector.predict(pil_image, text_queries)
    except Exception as e:
        logger.error(f"Inference failed: {e}")
        raise HTTPException(status_code=500, detail=f"Inference error: {str(e)}")
    
    processing_time = (time.perf_counter() - start_time) * 1000  # ms
    
    # Convert to response format
    results = [
        DetectionResult(
            label=d.label,
            confidence=d.confidence,
            bbox=BBox(**d.to_dict()["bbox"])
        )
        for d in detections
    ]
    
    logger.info(f"Processed image with {len(text_queries)} queries -> {len(results)} detections in {processing_time:.0f}ms")
    
    return PredictResponse(
        detections=results,
        num_detections=len(results),
        processing_time_ms=round(processing_time, 2)
    )


# For direct execution (development)
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
