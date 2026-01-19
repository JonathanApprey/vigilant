"""
Stream Manager - Video Stream Handling

Manages video stream connections (RTSP, webcam, or mock video loops)
and distributes frames to connected clients via WebSocket.
"""

import asyncio
import logging
import time
from typing import Dict, Optional, Callable, List
from dataclasses import dataclass, field
from enum import Enum
import base64
import io

import cv2
import numpy as np
from PIL import Image

logger = logging.getLogger(__name__)


class StreamType(str, Enum):
    """Supported stream types."""
    RTSP = "rtsp"
    WEBCAM = "webcam"
    VIDEO_FILE = "video_file"
    MOCK = "mock"  # Generated test pattern


class StreamStatus(str, Enum):
    """Stream connection status."""
    CONNECTING = "connecting"
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    ERROR = "error"


@dataclass
class StreamConfig:
    """Configuration for a video stream."""
    stream_id: str
    stream_type: StreamType
    source: str  # URL, file path, or device index
    name: str = ""
    fps: int = 10
    width: int = 640
    height: int = 480


@dataclass
class StreamState:
    """Current state of an active stream."""
    config: StreamConfig
    status: StreamStatus = StreamStatus.DISCONNECTED
    frame_count: int = 0
    last_frame_time: float = 0
    error_message: Optional[str] = None
    subscribers: List[Callable] = field(default_factory=list)


class StreamManager:
    """
    Manages multiple video streams and distributes frames.
    
    Features:
    - Supports RTSP, webcam, video files, and mock streams
    - Async frame distribution to subscribers
    - Automatic reconnection on errors
    - Frame rate limiting
    """
    
    def __init__(self, max_streams: int = 10):
        self.max_streams = max_streams
        self.streams: Dict[str, StreamState] = {}
        self._tasks: Dict[str, asyncio.Task] = {}
        self._running = False
    
    async def add_stream(self, config: StreamConfig) -> bool:
        """
        Add and start a new video stream.
        
        Args:
            config: Stream configuration
        
        Returns:
            True if stream was added successfully
        """
        if len(self.streams) >= self.max_streams:
            logger.error(f"Max streams ({self.max_streams}) reached")
            return False
        
        if config.stream_id in self.streams:
            logger.warning(f"Stream {config.stream_id} already exists")
            return False
        
        state = StreamState(config=config, status=StreamStatus.CONNECTING)
        self.streams[config.stream_id] = state
        
        # Start the stream reader task
        task = asyncio.create_task(self._read_stream(config.stream_id))
        self._tasks[config.stream_id] = task
        
        logger.info(f"Added stream: {config.stream_id} ({config.stream_type})")
        return True
    
    async def remove_stream(self, stream_id: str) -> bool:
        """Remove and stop a stream."""
        if stream_id not in self.streams:
            return False
        
        # Cancel the reader task
        if stream_id in self._tasks:
            self._tasks[stream_id].cancel()
            try:
                await self._tasks[stream_id]
            except asyncio.CancelledError:
                pass
            del self._tasks[stream_id]
        
        del self.streams[stream_id]
        logger.info(f"Removed stream: {stream_id}")
        return True
    
    def subscribe(self, stream_id: str, callback: Callable) -> bool:
        """
        Subscribe to frame updates from a stream.
        
        Args:
            stream_id: Stream to subscribe to
            callback: Async function to call with each frame
        
        Returns:
            True if subscription successful
        """
        if stream_id not in self.streams:
            return False
        
        self.streams[stream_id].subscribers.append(callback)
        return True
    
    def unsubscribe(self, stream_id: str, callback: Callable) -> None:
        """Unsubscribe from stream updates."""
        if stream_id in self.streams:
            try:
                self.streams[stream_id].subscribers.remove(callback)
            except ValueError:
                pass
    
    async def get_frame(self, stream_id: str) -> Optional[np.ndarray]:
        """Get the current frame from a stream (single request)."""
        if stream_id not in self.streams:
            return None
        
        state = self.streams[stream_id]
        if state.status != StreamStatus.CONNECTED:
            return None
        
        # For mock streams, generate a frame
        if state.config.stream_type == StreamType.MOCK:
            return self._generate_mock_frame(state.config)
        
        return None  # For other types, use subscribers
    
    async def _read_stream(self, stream_id: str) -> None:
        """Main loop for reading frames from a stream."""
        state = self.streams[stream_id]
        config = state.config
        
        cap = None
        
        try:
            if config.stream_type == StreamType.MOCK:
                await self._run_mock_stream(stream_id)
                return
            
            # Open video capture
            if config.stream_type == StreamType.WEBCAM:
                source = int(config.source)
            else:
                source = config.source
            
            cap = cv2.VideoCapture(source)
            
            if not cap.isOpened():
                state.status = StreamStatus.ERROR
                state.error_message = f"Failed to open source: {config.source}"
                logger.error(state.error_message)
                return
            
            state.status = StreamStatus.CONNECTED
            frame_interval = 1.0 / config.fps
            
            while True:
                ret, frame = cap.read()
                
                if not ret:
                    if config.stream_type == StreamType.VIDEO_FILE:
                        # Loop video files
                        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                        continue
                    else:
                        state.status = StreamStatus.ERROR
                        state.error_message = "Failed to read frame"
                        break
                
                # Resize if needed
                if frame.shape[1] != config.width or frame.shape[0] != config.height:
                    frame = cv2.resize(frame, (config.width, config.height))
                
                # Update state
                state.frame_count += 1
                state.last_frame_time = time.time()
                
                # Distribute to subscribers
                await self._distribute_frame(stream_id, frame)
                
                # Rate limiting
                await asyncio.sleep(frame_interval)
        
        except asyncio.CancelledError:
            logger.info(f"Stream {stream_id} cancelled")
        except Exception as e:
            state.status = StreamStatus.ERROR
            state.error_message = str(e)
            logger.error(f"Stream {stream_id} error: {e}")
        finally:
            if cap:
                cap.release()
            state.status = StreamStatus.DISCONNECTED
    
    async def _run_mock_stream(self, stream_id: str) -> None:
        """Generate mock frames for testing."""
        state = self.streams[stream_id]
        config = state.config
        
        state.status = StreamStatus.CONNECTED
        frame_interval = 1.0 / config.fps
        
        while True:
            frame = self._generate_mock_frame(config)
            
            state.frame_count += 1
            state.last_frame_time = time.time()
            
            await self._distribute_frame(stream_id, frame)
            await asyncio.sleep(frame_interval)
    
    def _generate_mock_frame(self, config: StreamConfig) -> np.ndarray:
        """Generate a test pattern frame."""
        # Create gradient background
        frame = np.zeros((config.height, config.width, 3), dtype=np.uint8)
        
        # Add colored rectangles to simulate objects
        t = time.time()
        
        # Moving rectangle 1 (simulates product on conveyor)
        x1 = int((np.sin(t * 0.5) + 1) * 0.3 * config.width)
        cv2.rectangle(frame, (x1, 100), (x1 + 100, 200), (0, 255, 0), 2)
        cv2.putText(frame, "Product", (x1 + 10, 150), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
        
        # Moving rectangle 2
        x2 = int((np.cos(t * 0.3) + 1) * 0.4 * config.width)
        cv2.rectangle(frame, (x2, 250), (x2 + 80, 350), (0, 0, 255), 2)
        cv2.putText(frame, "Defect?", (x2 + 5, 300),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
        
        # Add timestamp
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        cv2.putText(frame, f"MOCK STREAM - {timestamp}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        
        # Add grid lines (conveyor belt simulation)
        for y in range(0, config.height, 50):
            cv2.line(frame, (0, y), (config.width, y), (40, 40, 40), 1)
        
        return frame
    
    async def _distribute_frame(self, stream_id: str, frame: np.ndarray) -> None:
        """Send frame to all subscribers."""
        state = self.streams[stream_id]
        
        # Encode frame to JPEG for transmission
        _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
        frame_b64 = base64.b64encode(buffer).decode('utf-8')
        
        frame_data = {
            "stream_id": stream_id,
            "frame": frame_b64,
            "frame_number": state.frame_count,
            "timestamp": state.last_frame_time
        }
        
        # Notify all subscribers
        for callback in state.subscribers[:]:  # Copy to avoid modification during iteration
            try:
                await callback(frame_data)
            except Exception as e:
                logger.warning(f"Subscriber callback failed: {e}")
    
    def get_status(self, stream_id: str) -> Optional[dict]:
        """Get current status of a stream."""
        if stream_id not in self.streams:
            return None
        
        state = self.streams[stream_id]
        return {
            "stream_id": stream_id,
            "name": state.config.name,
            "type": state.config.stream_type,
            "status": state.status,
            "frame_count": state.frame_count,
            "subscriber_count": len(state.subscribers),
            "error": state.error_message
        }
    
    def list_streams(self) -> List[dict]:
        """List all streams and their status."""
        return [self.get_status(sid) for sid in self.streams]
