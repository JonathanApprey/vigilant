"""
ML Engine Client - HTTP Client for ML Service

Communicates with the ML Engine service to run inference.
"""

import logging
from typing import List, Dict, Any, Optional
import base64
import io

import httpx
from PIL import Image

logger = logging.getLogger(__name__)


class MLEngineClient:
    """
    HTTP client for the ML Engine inference service.
    
    Handles:
    - Health checks
    - Image upload and inference
    - Result parsing
    """
    
    def __init__(self, base_url: str = "http://localhost:8001"):
        self.base_url = base_url.rstrip("/")
        self._client = httpx.AsyncClient(timeout=30.0)
    
    async def health_check(self) -> bool:
        """Check if ML Engine is healthy."""
        try:
            response = await self._client.get(f"{self.base_url}/health")
            if response.status_code == 200:
                data = response.json()
                return data.get("model_loaded", False)
            return False
        except Exception as e:
            logger.warning(f"ML Engine health check failed: {e}")
            return False
    
    async def get_info(self) -> Dict[str, Any]:
        """Get ML Engine model info."""
        try:
            response = await self._client.get(f"{self.base_url}/info")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Failed to get ML Engine info: {e}")
            return {"error": str(e)}
    
    async def predict(
        self,
        image: Image.Image,
        queries: List[str]
    ) -> Dict[str, Any]:
        """
        Run inference on an image.
        
        Args:
            image: PIL Image to analyze
            queries: List of text queries for detection
        
        Returns:
            Prediction results with detections
        """
        # Convert image to bytes
        buffer = io.BytesIO()
        image.save(buffer, format="JPEG", quality=85)
        buffer.seek(0)
        
        # Prepare multipart form data
        files = {"image": ("frame.jpg", buffer, "image/jpeg")}
        data = {"queries": ",".join(queries)}
        
        try:
            response = await self._client.post(
                f"{self.base_url}/predict",
                files=files,
                data=data
            )
            response.raise_for_status()
            return response.json()
        except httpx.TimeoutException:
            logger.error("ML Engine prediction timed out")
            return {"error": "timeout", "detections": []}
        except Exception as e:
            logger.error(f"Prediction failed: {e}")
            return {"error": str(e), "detections": []}
    
    async def predict_from_base64(
        self,
        image_b64: str,
        queries: List[str]
    ) -> Dict[str, Any]:
        """
        Run inference on a base64-encoded image.
        
        Args:
            image_b64: Base64 encoded JPEG image
            queries: List of text queries
        
        Returns:
            Prediction results
        """
        # Decode base64 to PIL Image
        image_data = base64.b64decode(image_b64)
        image = Image.open(io.BytesIO(image_data))
        
        return await self.predict(image, queries)
    
    async def close(self) -> None:
        """Close the HTTP client."""
        await self._client.aclose()
