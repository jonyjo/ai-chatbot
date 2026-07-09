"""
Global model cache to prevent reloading on every server restart.
"""

import os
import pickle
from pathlib import Path
from sentence_transformers import SentenceTransformer
from app.utils.logging import get_logger

logger = get_logger("services.model_cache")

# Global cache variable
_embedding_model = None
_MODEL_CACHE_DIR = Path("./model_cache")
_MODEL_CACHE_FILE = _MODEL_CACHE_DIR / "embedding_model.pkl"

class ModelCache:
    """Cache embedding models to disk to avoid reloading."""
    
    @staticmethod
    def get_embedding_model(model_name: str = "all-MiniLM-L6-v2"):
        """Get cached embedding model or load it."""
        global _embedding_model
        
        if _embedding_model is not None:
            logger.info("Returning cached embedding model from memory")
            return _embedding_model
        
        # Try to load from disk cache
        if _MODEL_CACHE_FILE.exists():
            logger.info(f"Loading embedding model from disk cache: {_MODEL_CACHE_FILE}")
            try:
                with open(_MODEL_CACHE_FILE, "rb") as f:
                    _embedding_model = pickle.load(f)
                logger.info("Successfully loaded model from disk cache")
                return _embedding_model
            except Exception as e:
                logger.warning(f"Failed to load model from cache: {e}")
        
        # Load fresh model
        logger.info(f"Loading embedding model fresh: {model_name}")
        _embedding_model = SentenceTransformer(model_name)
        
        # Save to disk cache
        try:
            _MODEL_CACHE_DIR.mkdir(exist_ok=True)
            with open(_MODEL_CACHE_FILE, "wb") as f:
                pickle.dump(_embedding_model, f)
            logger.info(f"Saved embedding model to disk cache: {_MODEL_CACHE_FILE}")
        except Exception as e:
            logger.warning(f"Failed to save model to cache: {e}")
        
        return _embedding_model

# Initialize cache on module load
ModelCache.get_embedding_model()