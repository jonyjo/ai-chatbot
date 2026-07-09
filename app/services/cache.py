"""
LRU Cache for chat responses to improve performance.
"""

from functools import lru_cache
import hashlib
import json
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
from collections import OrderedDict
import time

from app.utils.logging import get_logger

logger = get_logger("services.cache")


class TimeBasedLRUCache:
    """LRU Cache with TTL (Time To Live) support."""
    
    def __init__(self, max_size: int = 100, ttl_seconds: int = 3600):
        """
        Initialize cache.
        
        Args:
            max_size: Maximum number of items to cache
            ttl_seconds: Time to live for cache entries (default 1 hour)
        """
        self.cache = OrderedDict()
        self.max_size = max_size
        self.ttl_seconds = ttl_seconds
        self.timestamps = {}
    
    def _generate_key(self, question: str, context_hash: str, session_id: str) -> str:
        """Generate a unique cache key."""
        content = f"{question}_{context_hash}_{session_id}"
        return hashlib.md5(content.encode()).hexdigest()
    
    def get(self, question: str, context_hash: str, session_id: str) -> Optional[str]:
        """Get cached response if exists and not expired."""
        key = self._generate_key(question, context_hash, session_id)
        
        if key in self.cache:
            # Check if expired
            if time.time() - self.timestamps[key] > self.ttl_seconds:
                # Remove expired entry
                del self.cache[key]
                del self.timestamps[key]
                logger.debug(f"Cache entry expired for key: {key[:8]}...")
                return None
            
            # Move to end (most recently used)
            self.cache.move_to_end(key)
            logger.info(f"🎯 Cache HIT for question: '{question[:50]}...'")
            return self.cache[key]
        
        logger.debug(f"Cache MISS for question: '{question[:50]}...'")
        return None
    
    def set(self, question: str, context_hash: str, session_id: str, response: str):
        """Store response in cache."""
        key = self._generate_key(question, context_hash, session_id)
        
        # If cache is full, remove oldest item
        if len(self.cache) >= self.max_size:
            oldest_key, _ = self.cache.popitem(last=False)
            del self.timestamps[oldest_key]
            logger.debug(f"Cache evicted oldest entry: {oldest_key[:8]}...")
        
        # Add new entry
        self.cache[key] = response
        self.timestamps[key] = time.time()
        logger.info(f"💾 Cached response for question: '{question[:50]}...'")
    
    def clear(self):
        """Clear all cache."""
        self.cache.clear()
        self.timestamps.clear()
        logger.info("Cache cleared")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        return {
            "size": len(self.cache),
            "max_size": self.max_size,
            "ttl_seconds": self.ttl_seconds,
            "keys": list(self.cache.keys())[:10]  # First 10 keys
        }


# Global cache instance
_response_cache = TimeBasedLRUCache(max_size=100, ttl_seconds=3600)


def get_cache_stats():
    """Get cache statistics."""
    return _response_cache.get_stats()


def clear_cache():
    """Clear all cached responses."""
    _response_cache.clear()


def compute_context_hash(context: str) -> str:
    """Compute a hash of the context for cache key."""
    if not context:
        return "empty"
    return hashlib.md5(context.encode()).hexdigest()[:16]