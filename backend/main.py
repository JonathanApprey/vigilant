"""
Backend Main Entry Point - FastAPI Orchestration Service

This service acts as the central orchestrator for the Vigilant platform:
- Manages video stream connections
- Routes inspection requests to the ML Engine
- Broadcasts results to connected frontends via WebSocket
- Stores configuration in Redis
"""

import logging
from typing import Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers import streams, inspections, alerts
from services.redis_client import RedisClient
from services.ml_client import MLEngineClient
from config import settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Global service clients
redis_client: Optional[RedisClient] = None
ml_client: Optional[MLEngineClient] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan handler.
    Initializes Redis and ML Engine clients on startup.
    """
    global redis_client, ml_client
    
    logger.info("Starting Vigilant Backend...")
    
    # Initialize Redis
    redis_client = RedisClient(settings.REDIS_URL)
    await redis_client.connect()
    
    # Initialize ML Engine client
    ml_client = MLEngineClient(settings.ML_ENGINE_URL)
    
    # Store clients in app state for access in routes
    app.state.redis = redis_client
    app.state.ml_client = ml_client
    
    logger.info("Backend ready to serve requests")
    yield
    
    # Cleanup
    logger.info("Shutting down Backend...")
    await redis_client.disconnect()


# Create FastAPI app
app = FastAPI(
    title="Vigilant Backend",
    description="Orchestration service for real-time visual inspection",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(streams.router, prefix="/api/streams", tags=["Streams"])
app.include_router(inspections.router, prefix="/api/inspect", tags=["Inspections"])
app.include_router(alerts.router, prefix="/api/alerts", tags=["Alerts"])


@app.get("/health")
async def health_check():
    """Check service health."""
    redis_ok = redis_client.is_connected if redis_client else False
    ml_ok = await ml_client.health_check() if ml_client else False
    
    return {
        "status": "healthy" if redis_ok and ml_ok else "degraded",
        "redis": "connected" if redis_ok else "disconnected",
        "ml_engine": "connected" if ml_ok else "disconnected"
    }


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": "Vigilant Backend",
        "version": "1.0.0",
        "docs": "/docs"
    }


# For direct execution (development)
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
