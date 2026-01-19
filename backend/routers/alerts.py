"""
Alerts Router - Detection Alert Management API

Provides endpoints for:
- Viewing detected anomalies/alerts
- Managing alert history
- WebSocket for real-time alert notifications
"""

import asyncio
import logging
import time
from typing import List, Optional

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Request
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

router = APIRouter()

# Connected alert subscribers
alert_subscribers: List[WebSocket] = []


class Alert(BaseModel):
    """Alert for a detected anomaly."""
    id: str
    stream_id: str
    label: str
    confidence: float
    bbox: dict
    timestamp: float
    frame_number: int
    thumbnail_b64: Optional[str] = None


class AlertListResponse(BaseModel):
    """Response with list of alerts."""
    alerts: List[Alert]
    total: int


@router.get("/", response_model=AlertListResponse)
async def get_alerts(
    request: Request,
    limit: int = 50,
    stream_id: Optional[str] = None
):
    """
    Get recent alerts.
    
    Args:
        limit: Maximum number of alerts to return
        stream_id: Optional filter by stream
    """
    redis = request.app.state.redis
    
    alerts = await redis.get_alerts(limit)
    
    # Filter by stream if specified
    if stream_id:
        alerts = [a for a in alerts if a.get("stream_id") == stream_id]
    
    return AlertListResponse(
        alerts=[Alert(**a) for a in alerts],
        total=len(alerts)
    )


@router.delete("/")
async def clear_alerts(request: Request):
    """Clear all alerts."""
    redis = request.app.state.redis
    
    await redis.clear_alerts()
    
    return {"status": "cleared"}


@router.websocket("/ws")
async def alerts_websocket(websocket: WebSocket):
    """
    WebSocket for real-time alert notifications.
    
    Clients receive push notifications when new alerts are detected.
    """
    await websocket.accept()
    alert_subscribers.append(websocket)
    logger.info(f"Alert WebSocket connected. Total subscribers: {len(alert_subscribers)}")
    
    try:
        while True:
            # Keep connection alive
            try:
                data = await asyncio.wait_for(
                    websocket.receive_text(),
                    timeout=60.0
                )
                if data == "ping":
                    await websocket.send_text("pong")
            except asyncio.TimeoutError:
                await websocket.send_json({"type": "heartbeat"})
    except WebSocketDisconnect:
        logger.info("Alert WebSocket disconnected")
    except Exception as e:
        logger.error(f"Alert WebSocket error: {e}")
    finally:
        if websocket in alert_subscribers:
            alert_subscribers.remove(websocket)


async def broadcast_alert(alert: dict):
    """Broadcast an alert to all connected subscribers."""
    disconnected = []
    
    for ws in alert_subscribers:
        try:
            await ws.send_json({"type": "alert", "data": alert})
        except Exception:
            disconnected.append(ws)
    
    # Clean up disconnected clients
    for ws in disconnected:
        if ws in alert_subscribers:
            alert_subscribers.remove(ws)


# Utility function to create and broadcast an alert
async def create_alert(
    redis,
    stream_id: str,
    detection: dict,
    frame_number: int,
    thumbnail_b64: Optional[str] = None
) -> Alert:
    """
    Create and store a new alert.
    
    Args:
        redis: Redis client
        stream_id: Source stream ID
        detection: Detection result from ML Engine
        frame_number: Frame number where detection occurred
        thumbnail_b64: Optional cropped image of detection
    
    Returns:
        Created alert object
    """
    alert_data = {
        "id": f"{stream_id}-{frame_number}-{int(time.time() * 1000)}",
        "stream_id": stream_id,
        "label": detection["label"],
        "confidence": detection["confidence"],
        "bbox": detection["bbox"],
        "timestamp": time.time(),
        "frame_number": frame_number,
        "thumbnail_b64": thumbnail_b64
    }
    
    await redis.add_alert(alert_data)
    await broadcast_alert(alert_data)
    
    return Alert(**alert_data)
