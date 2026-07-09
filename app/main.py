"""
FastAPI application factory.

Creates the app with:
  - Lifespan context manager for clean startup/shutdown
  - Dependency injection of all services via app.state
  - CORS, routing, and middleware configuration
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routes.chat import router as chat_router
from app.services.embeddings import EmbeddingService
from app.services.history import ChatHistoryStore
from app.services.llm import create_llm_provider
from app.services.rag import RAGService
from app.utils.logging import get_logger, setup_logging
from app.services.web_crawler import WebCrawler
from app.services.website_rag import WebsiteRAGService

@asynccontextmanager
async def lifespan(application: FastAPI):
    """
    Startup / shutdown lifecycle.

    On startup:  initialize all services and attach to app.state.
    On shutdown: clean up resources.
    """
    settings = get_settings()
    setup_logging(settings.LOG_LEVEL)
    logger = get_logger("main")

    logger.info("=" * 60)
    logger.info("  %s v%s — Starting up", settings.APP_NAME, settings.APP_VERSION)
    logger.info("=" * 60)

    # ── Initialize services ──────────────────────────────────────────
    logger.info("Initializing embedding service (model=%s)...", settings.EMBEDDING_MODEL)
    embedding_service = EmbeddingService(model_name=settings.EMBEDDING_MODEL)

    # Warm-up embedding model so it doesn't load during first request
    logger.info("Warming up embedding model...")
    try:
        embedding_service.encode("This is a warm-up sentence for the embedding model.")
        logger.info("Embedding model warmed up successfully")
    except Exception as e:
        logger.warning("Embedding warm-up failed: %s", e)

    web_crawler = WebCrawler()

    website_rag = WebsiteRAGService(
        embedding_service=embedding_service,
        chroma_path=settings.CHROMA_DB_PATH,  # Add this
    )
    
    logger.info("Initializing RAG service (collection=%s, top_k=%d)...", settings.CHROMA_COLLECTION, settings.RAG_TOP_K)
    rag_service = RAGService(
        embedding_service=embedding_service,
        chroma_path=settings.CHROMA_DB_PATH,
        collection_name=settings.CHROMA_COLLECTION,
        top_k=settings.RAG_TOP_K,
    )

    logger.info("Initializing LLM provider (%s)...", settings.LLM_PROVIDER.value)
    llm_provider = create_llm_provider(settings)

    logger.info("Initializing chat history store...")
    history_store = ChatHistoryStore(
        max_length=settings.MAX_HISTORY_LENGTH,
        persist_path=settings.HISTORY_PERSIST_PATH,
        persist_enabled=settings.HISTORY_PERSIST_ENABLED,
    )

    # ── Attach to app.state for dependency injection ─────────────────
    application.state.settings = settings
    application.state.embedding_service = embedding_service
    application.state.rag = rag_service
    application.state.llm = llm_provider
    application.state.history = history_store
    application.state.web_crawler = web_crawler
    application.state.website_rag = website_rag
    logger.info("All services initialized — ready to serve requests")
    logger.info(
        "  LLM:     %s / %s", llm_provider.provider_name, llm_provider.model_name
    )
    logger.info("  RAG:     %d documents in collection", rag_service.collection_count)
    logger.info("  History: %d sessions loaded", history_store.session_count)
    logger.info("=" * 60)

    yield  # ← App is running

    # ── Shutdown ─────────────────────────────────────────────────────
    logger.info("Shutting down %s...", settings.APP_NAME)


def create_app() -> FastAPI:
    """
    Build and configure the FastAPI application.

    This factory pattern makes it easy to:
      - Create fresh instances for testing
      - Override settings for different environments
      - Import the app from anywhere
    """
    settings = get_settings()

    application = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="A scalable, extensible RAG-powered AI chatbot API",
        lifespan=lifespan,
    )

    # ── CORS ─────────────────────────────────────────────────────────
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Routes ───────────────────────────────────────────────────────
    application.include_router(chat_router, tags=["Chat"])

    return application


# Module-level app instance — used by `uvicorn app.main:app`
app = create_app()
