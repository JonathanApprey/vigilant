"""
Inspections Router - Detection Configuration API

Provides endpoints for:
- Setting inspection prompts (what to detect)
- Triggering inspections on streams
- Managing detection configurations
"""

import logging
import time
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

router = APIRouter()


class InspectionConfig(BaseModel):
    """Configuration for what to inspect in a stream."""
    stream_id: str
    prompts: List[str] = Field(..., description="Text queries for detection")
    confidence_threshold: float = Field(default=0.3, ge=0.0, le=1.0)
    interval_ms: int = Field(default=500, ge=100, le=5000)
    enabled: bool = Field(default=True)


class InspectionConfigResponse(BaseModel):
    """Response with current inspection config."""
    stream_id: str
    prompts: List[str]
    confidence_threshold: float
    interval_ms: int
    enabled: bool
    created_at: Optional[float] = None
    updated_at: Optional[float] = None


class InspectRequest(BaseModel):
    """Request to run a single inspection on an image."""
    image_b64: str = Field(..., description="Base64-encoded JPEG image")
    prompts: List[str] = Field(..., description="Text queries for detection")
    confidence_threshold: float = Field(default=0.3)


class Detection(BaseModel):
    """Single detection result."""
    label: str
    confidence: float
    bbox: dict


class InspectResponse(BaseModel):
    """Response from a single inspection."""
    detections: List[Detection]
    num_detections: int
    processing_time_ms: float


@router.post("/config", response_model=InspectionConfigResponse)
async def set_inspection_config(config: InspectionConfig, request: Request):
    """
    Set inspection configuration for a stream.
    
    This defines what the system should look for in the video stream.
    """
    redis = request.app.state.redis
    
    config_data = {
        **config.model_dump(),
        "updated_at": time.time()
    }
    
    # Check if config exists
    existing = await redis.get_config(config.stream_id)
    if existing:
        config_data["created_at"] = existing.get("created_at", time.time())
    else:
        config_data["created_at"] = time.time()
    
    await redis.save_config(config.stream_id, config_data)
    
    logger.info(f"Set inspection config for stream {config.stream_id}: {config.prompts}")
    
    return InspectionConfigResponse(**config_data)


@router.get("/config/{stream_id}", response_model=InspectionConfigResponse)
async def get_inspection_config(stream_id: str, request: Request):
    """Get inspection configuration for a stream."""
    redis = request.app.state.redis
    
    config = await redis.get_config(stream_id)
    if not config:
        raise HTTPException(status_code=404, detail="Configuration not found")
    
    return InspectionConfigResponse(**config)


@router.delete("/config/{stream_id}")
async def delete_inspection_config(stream_id: str, request: Request):
    """Delete inspection configuration for a stream."""
    redis = request.app.state.redis
    
    await redis.delete_config(stream_id)
    
    return {"status": "deleted", "stream_id": stream_id}


@router.get("/config", response_model=List[InspectionConfigResponse])
async def list_inspection_configs(request: Request):
    """List all inspection configurations."""
    redis = request.app.state.redis
    
    configs = await redis.get_all_configs()
    
    return [InspectionConfigResponse(**c) for c in configs.values()]


@router.post("/run", response_model=InspectResponse)
async def run_inspection(inspect_request: InspectRequest, request: Request):
    """
    Run a single inspection on a provided image.
    
    This is useful for testing or one-off inspections without
    setting up a video stream.
    """
    ml_client = request.app.state.ml_client
    
    result = await ml_client.predict_from_base64(
        inspect_request.image_b64,
        inspect_request.prompts
    )
    
    if "error" in result and result["error"]:
        raise HTTPException(status_code=500, detail=result["error"])
    
    detections = [
        Detection(
            label=d["label"],
            confidence=d["confidence"],
            bbox=d["bbox"]
        )
        for d in result.get("detections", [])
    ]
    
    return InspectResponse(
        detections=detections,
        num_detections=len(detections),
        processing_time_ms=result.get("processing_time_ms", 0)
    )
