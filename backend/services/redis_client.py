"""
Redis Client - Configuration and State Storage

Handles persistence of:
- Inspection configurations (prompts per stream)
- Alert history
- Stream metadata
"""

import logging
from typing import Optional, List, Dict, Any
import json

import redis.asyncio as redis

logger = logging.getLogger(__name__)


class RedisClient:
    """
    Async Redis client for Vigilant backend.
    
    Key structure:
    - vigilant:config:{stream_id} -> Inspection config JSON
    - vigilant:alerts -> List of recent alerts
    - vigilant:streams -> Set of active stream IDs
    """
    
    def __init__(self, url: str = "redis://localhost:6379"):
        self.url = url
        self._client: Optional[redis.Redis] = None
        self._connected = False
    
    async def connect(self) -> None:
        """Establish connection to Redis."""
        try:
            self._client = redis.from_url(
                self.url,
                encoding="utf-8",
                decode_responses=True
            )
            # Test connection
            await self._client.ping()
            self._connected = True
            logger.info(f"Connected to Redis at {self.url}")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            self._connected = False
            raise
    
    async def disconnect(self) -> None:
        """Close Redis connection."""
        if self._client:
            await self._client.close()
            self._connected = False
            logger.info("Disconnected from Redis")
    
    @property
    def is_connected(self) -> bool:
        return self._connected
    
    # Inspection Configuration
    async def save_config(self, stream_id: str, config: Dict[str, Any]) -> None:
        """Save inspection configuration for a stream."""
        key = f"vigilant:config:{stream_id}"
        await self._client.set(key, json.dumps(config))
        await self._client.sadd("vigilant:streams", stream_id)
        logger.debug(f"Saved config for stream {stream_id}")
    
    async def get_config(self, stream_id: str) -> Optional[Dict[str, Any]]:
        """Get inspection configuration for a stream."""
        key = f"vigilant:config:{stream_id}"
        data = await self._client.get(key)
        if data:
            return json.loads(data)
        return None
    
    async def delete_config(self, stream_id: str) -> None:
        """Delete configuration for a stream."""
        key = f"vigilant:config:{stream_id}"
        await self._client.delete(key)
        await self._client.srem("vigilant:streams", stream_id)
    
    async def get_all_configs(self) -> Dict[str, Dict[str, Any]]:
        """Get all stream configurations."""
        stream_ids = await self._client.smembers("vigilant:streams")
        configs = {}
        for sid in stream_ids:
            config = await self.get_config(sid)
            if config:
                configs[sid] = config
        return configs
    
    # Alerts
    async def add_alert(self, alert: Dict[str, Any]) -> None:
        """Add an alert to the alert list."""
        await self._client.lpush("vigilant:alerts", json.dumps(alert))
        # Keep only last 1000 alerts
        await self._client.ltrim("vigilant:alerts", 0, 999)
    
    async def get_alerts(self, count: int = 50) -> List[Dict[str, Any]]:
        """Get recent alerts."""
        alerts = await self._client.lrange("vigilant:alerts", 0, count - 1)
        return [json.loads(a) for a in alerts]
    
    async def clear_alerts(self) -> None:
        """Clear all alerts."""
        await self._client.delete("vigilant:alerts")
