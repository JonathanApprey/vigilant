"""
Backend Configuration

Uses pydantic-settings for environment variable management.
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Service URLs
    ML_ENGINE_URL: str = "http://localhost:8001"
    REDIS_URL: str = "redis://localhost:6379"
    
    # Stream settings
    DEFAULT_FPS: int = 10
    MAX_STREAMS: int = 10
    FRAME_BUFFER_SIZE: int = 5
    
    # Inspection settings
    DETECTION_INTERVAL_MS: int = 500  # Min ms between detections per stream
    DEFAULT_CONFIDENCE_THRESHOLD: float = 0.3
    
    # WebSocket settings
    WS_HEARTBEAT_INTERVAL: int = 30
    
    class Config:
        env_prefix = "VIGILANT_"
        case_sensitive = False


settings = Settings()
