"""
Streams Router - Video Stream Management API

Provides endpoints for:
- Creating/managing video streams
- WebSocket connections for live frame updates
"""

import asyncio
import logging
from typing import Optional

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException, Request
from pydantic import BaseModel, Field

from services.stream_manager import StreamManager, StreamConfig, StreamType

logger = logging.getLogger(__name__)

router = APIRouter()

# Global stream manager instance
stream_manager = StreamManager()


class CreateStreamRequest(BaseModel):
    """Request to create a new stream."""
    stream_id: str = Field(..., description="Unique identifier for the stream")
    stream_type: StreamType = Field(default=StreamType.MOCK)
    source: str = Field(default="", description="Source URL/path (empty for mock)")
    name: str = Field(default="", description="Display name")
    fps: int = Field(default=10, ge=1, le=30)
    width: int = Field(default=640, ge=320, le=1920)
    height: int = Field(default=480, ge=240, le=1080)


class StreamResponse(BaseModel):
    """Stream information response."""
    stream_id: str
    name: str
    type: StreamType
    status: str
    frame_count: int
    subscriber_count: int
    error: Optional[str] = None


@router.post("/", response_model=StreamResponse)
async def create_stream(request: CreateStreamRequest):
    """Create a new video stream."""
    config = StreamConfig(
        stream_id=request.stream_id,
        stream_type=request.stream_type,
        source=request.source or request.stream_id,
        name=request.name or request.stream_id,
        fps=request.fps,
        width=request.width,
        height=request.height
    )
    
    success = await stream_manager.add_stream(config)
    if not success:
        raise HTTPException(status_code=400, detail="Failed to create stream")
    
    # Wait briefly for connection
    await asyncio.sleep(0.5)
    
    status = stream_manager.get_status(request.stream_id)
    return StreamResponse(**status)


@router.get("/", response_model=list[StreamResponse])
async def list_streams():
    """List all active streams."""
    streams = stream_manager.list_streams()
    return [StreamResponse(**s) for s in streams]


@router.get("/{stream_id}", response_model=StreamResponse)
async def get_stream(stream_id: str):
    """Get status of a specific stream."""
    status = stream_manager.get_status(stream_id)
    if not status:
        raise HTTPException(status_code=404, detail="Stream not found")
    return StreamResponse(**status)


@router.delete("/{stream_id}")
async def delete_stream(stream_id: str):
    """Stop and remove a stream."""
    success = await stream_manager.remove_stream(stream_id)
    if not success:
        raise HTTPException(status_code=404, detail="Stream not found")
    return {"status": "deleted", "stream_id": stream_id}


@router.websocket("/{stream_id}/ws")
async def stream_websocket(websocket: WebSocket, stream_id: str):
    """
    WebSocket endpoint for live video stream.
    
    Clients connect here to receive real-time frame updates.
    Each message contains:
    - stream_id: Source stream
    - frame: Base64-encoded JPEG
    - frame_number: Sequential frame count
    - timestamp: Frame timestamp
    """
    await websocket.accept()
    logger.info(f"WebSocket connected for stream: {stream_id}")
    
    # Create callback for this connection
    async def send_frame(frame_data: dict):
        try:
            await websocket.send_json(frame_data)
        except Exception as e:
            logger.warning(f"Failed to send frame: {e}")
    
    # Subscribe to stream
    if not stream_manager.subscribe(stream_id, send_frame):
        await websocket.close(code=4004, reason="Stream not found")
        return
    
    try:
        # Keep connection alive
        while True:
            # Wait for client messages (ping/pong or close)
            try:
                data = await asyncio.wait_for(
                    websocket.receive_text(),
                    timeout=60.0
                )
                if data == "ping":
                    await websocket.send_text("pong")
            except asyncio.TimeoutError:
                # Send heartbeat
                await websocket.send_json({"type": "heartbeat"})
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for stream: {stream_id}")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
    finally:
        stream_manager.unsubscribe(stream_id, send_frame)
