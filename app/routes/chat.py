"""
Chat API routes.

Provides:
  POST /chat-stream     — Stream a chat response
  GET  /health          — Health check
  GET  /sessions        — List active sessions
  DELETE /sessions/{id} — Clear a session
"""
from __future__ import annotations

import re
import hashlib

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from bs4 import BeautifulSoup

from app.models import (
    ChatRequest,
    HealthResponse,
    SessionListResponse,
    IngestRequest,
    IngestResponse,
    IndexPageRequest,
)
from app.utils.logging import get_logger
from app.services.cache import _response_cache, compute_context_hash, get_cache_stats, clear_cache

logger = get_logger("routes.chat")

router = APIRouter()

URL_REGEX = r"(https?://[^\s]+|www\.[^\s]+)"


def extract_url_from_message(message: str) -> str | None:
    """Extract the first URL from a message."""
    match = re.search(URL_REGEX, message)
    if not match:
        return None
    
    raw_url = match.group(0)
    if raw_url.startswith("www."):
        return f"https://{raw_url}"
    if not raw_url.startswith("http"):
        return f"https://{raw_url}"
    return raw_url


@router.post("/chat-stream", summary="Stream a chat response")
async def chat_stream(body: ChatRequest, request: Request):
    settings = request.app.state.settings
    llm = request.app.state.llm
    rag = request.app.state.rag
    history = request.app.state.history
    crawler = request.app.state.web_crawler
    website_rag = request.app.state.website_rag

    session_id = body.session_id
    message = body.message.strip()

    logger.info("Chat request — session=%s, message='%s...'", session_id, message[:120])

    context = ""
    url = body.page_url or extract_url_from_message(message)

    if url:
        logger.info("🔗 Page context: %s", url)
        
        # Index if not already indexed for this session
        if not website_rag.has_website_indexed(session_id, url):
            logger.info(f"First time seeing {url} for session {session_id} - indexing...")
            try:
                text = await crawler.crawl(url)
                chunks_indexed = await website_rag.index_website(session_id, url, text)
                logger.info(f"Indexed {chunks_indexed} chunks for {url}")
            except Exception as e:
                logger.error(f"Failed to index website: {e}")
        
        # Retrieve from indexed content
        if body.page_url:
            clean_question = message
        else:
            clean_question = re.sub(URL_REGEX, "", message).strip()
        
        if not clean_question:
            clean_question = "What is this website about? Please provide a comprehensive overview."
        
        context = website_rag.retrieve_for_session(
            session_id=session_id,
            question=clean_question,
            url=url,
            top_k=3
        )
        
        if context:
            logger.info(f"✅ Retrieved {len(context)} chars of context from indexed website")
        else:
            logger.warning(f"No relevant context found for {url}")
            context = "I don't have enough information about this page to answer that question."
    else:
        context = rag.retrieve(message)

    # Debug logging
    if context:
        logger.debug(f"Context length: {len(context)} chars")

    history_text = history.get_history_text(session_id)
    
    # Compute context hash for cache key
    context_hash = compute_context_hash(context)
    
    # Check cache for identical question with same context
    cached_response = _response_cache.get(message, context_hash, session_id)
    
    if cached_response:
        # Return cached response as a stream
        async def cached_stream():
            yield cached_response
        
        # Still add to history
        history.add_message(session_id, "user", message)
        history.add_message(session_id, "assistant", cached_response)
        
        return StreamingResponse(cached_stream(), media_type="text/plain")
    
    # Not cached - generate new response
    prompt = _build_prompt(
        system_prompt=settings.SYSTEM_PROMPT,
        context=context,
        history=history_text,
        user_message=message,
    )

    async def token_stream():
        full_response = ""
        try:
            async for token in llm.stream_generate(prompt):
                full_response += token
                yield token
            
            # Cache the complete response
            if full_response and len(full_response) > 10:
                _response_cache.set(message, context_hash, session_id, full_response)
                logger.info(f"Response cached for future requests")
                
        except Exception as e:
            logger.error(f"LLM streaming failed: {e}")
            error_msg = f"\n\n[Error: {str(e)}]"
            yield error_msg
            full_response = error_msg
        finally:
            history.add_message(session_id, "user", message)
            history.add_message(session_id, "assistant", full_response)
            logger.info(f"Response complete — session={session_id}, tokens={len(full_response)}")

    return StreamingResponse(token_stream(), media_type="text/plain")


@router.get("/cache/stats", summary="Get cache statistics")
async def cache_stats():
    """Get cache performance statistics."""
    stats = get_cache_stats()
    return {
        "status": "success",
        "cache": stats
    }


@router.delete("/cache/clear", summary="Clear response cache")
async def clear_cache_endpoint():
    """Clear all cached responses."""
    clear_cache()
    return {
        "status": "success",
        "message": "Cache cleared successfully"
    }

# ── Health ───────────────────────────────────────────────────────────────────
@router.get("/health", response_model=HealthResponse, summary="Health check")
async def health_check(request: Request):
    """Return the service health status and configuration info."""
    settings = request.app.state.settings
    return HealthResponse(
        status="ok",
        version=settings.APP_VERSION,
        llm_provider=settings.LLM_PROVIDER.value,
        llm_model=settings.LLM_MODEL,
    )


# ── Sessions ─────────────────────────────────────────────────────────────────


@router.get(
    "/sessions",
    response_model=SessionListResponse,
    summary="List active sessions",
)
async def list_sessions(request: Request):
    """Return metadata for all active chat sessions."""
    history = request.app.state.history
    sessions = history.list_sessions()
    return SessionListResponse(sessions=sessions, total=len(sessions))


@router.get("/sessions/{session_id}", summary="Get session history")
async def get_session(session_id: str, request: Request):
    """Return all messages for a given session."""
    history = request.app.state.history
    messages = history.get_history(session_id)
    return {"session_id": session_id, "messages": messages}


@router.delete("/sessions/{session_id}", summary="Clear a session")
async def clear_session(session_id: str, request: Request):
    """Delete all messages for a given session."""
    history = request.app.state.history
    existed = history.clear_session(session_id)
    if not existed:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"status": "cleared", "session_id": session_id}


@router.get("/cache/view", summary="View cached responses")
async def view_cache(request: Request):
    """View cached responses (for debugging)."""
    from app.services.cache import _response_cache
    
    cached_items = []
    for key, value in list(_response_cache.cache.items())[:10]:  # Show first 10
        cached_items.append({
            "key": key[:16] + "...",
            "response_preview": value[:100] + "...",
            "timestamp": _response_cache.timestamps.get(key)
        })
    
    return {
        "total_cached": len(_response_cache.cache),
        "max_size": _response_cache.max_size,
        "ttl_seconds": _response_cache.ttl_seconds,
        "items": cached_items
    }


@router.post("/analyze-page", summary="Analyze webpage content")
async def analyze_page(request: Request):
    """Endpoint for extension to analyze current page."""
    try:
        body = await request.json()
        page_data = body.get("page_data", {})
        
        context = f"""
        URL: {page_data.get('url', '')}
        Title: {page_data.get('title', '')}
        Description: {page_data.get('description', '')}
        Headings: {page_data.get('headings', '')}

        Main Content:
        {page_data.get('content', '')[:4000]}
        """
        
        prompt = f"""You are a helpful AI assistant. Based on the webpage content below, provide a comprehensive summary of what this website/page is about.

        Webpage Information:
        {context}

        Please provide:
        1. A brief overview of what this site/page is about
        2. Key topics or products mentioned
        3. Any notable features or services

        Your response should be helpful and informative for someone visiting this page."""
        
        # Use existing LLM to generate response
        llm = request.app.state.llm
        full_response = ""
        async for token in llm.stream_generate(prompt):
            full_response += token
        
        return {"success": True, "analysis": full_response}
        
    except Exception as e:
        logger.error(f"Page analysis failed: {e}")
        return {"success": False, "error": str(e)}

# ── Index Page (from extension) ──────────────────────────────────────────────

@router.post("/index-page", summary="Index current page content from extension")
async def index_page(body: IndexPageRequest, request: Request):
    """Accept page content extracted by the extension and index it."""
    website_rag = request.app.state.website_rag
    crawler = request.app.state.web_crawler

    logger.info("Index-page request — url=%s, session=%s", body.url, body.session_id)

    # If the extension didn't send enough content, fall back to crawling
    text = body.content
    if not text or len(text.strip()) < 200:
        logger.info("Extension content too short, falling back to crawl")
        try:
            text = await crawler.crawl(body.url)
        except Exception as e:
            logger.error("Crawl fallback failed: %s", e)
            return {
                "status": "error",
                "url": body.url,
                "detail": f"Could not retrieve content: {e}",
            }

    try:
        chunks_indexed = await website_rag.index_website(body.session_id, body.url, text)
        logger.info("Indexed %d chunks for %s", chunks_indexed, body.url)
        return {
            "status": "success",
            "url": body.url,
            "chunks_indexed": chunks_indexed,
        }
    except Exception as e:
        logger.error("Indexing failed: %s", e)
        return {
            "status": "error",
            "url": body.url,
            "detail": str(e),
        }


# ── Ingest ───────────────────────────────────────────────────────────────────

@router.post("/ingest", response_model=IngestResponse, summary="Ingest website content")
async def ingest_url(body: IngestRequest, request: Request):
    url = body.url
    rag = request.app.state.rag
    embedding_service = request.app.state.embedding_service
    crawler = request.app.state.web_crawler   # ← Use shared crawler

    logger.info("Ingestion request for URL: %s", url)

    try:
        text = await crawler.crawl(url)        # ← Now using shared crawler

        if not text.strip():
            raise HTTPException(
                status_code=400,
                detail="Could not retrieve any content from the specified URL.",
            )

        chunks = _chunk_text(text)
        if not chunks:
            raise HTTPException(
                status_code=400,
                detail="Scraped content is too short to chunk.",
            )

        logger.info("Generating embeddings for %d chunks...", len(chunks))
        embeddings = embedding_service.encode_batch(chunks)

        url_hash = hashlib.md5(url.encode("utf-8")).hexdigest()[:8]
        ids = [f"url-{url_hash}-{i}" for i in range(len(chunks))]

        rag.add_documents(documents=chunks, embeddings=embeddings, ids=ids)

        logger.info("Successfully added %d documents to collection", len(chunks))
        return IngestResponse(
            status="success",
            url=url,
            chunks_ingested=len(chunks),
            message=f"Successfully ingested {len(chunks)} chunks from {url}.",
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Ingestion failed")
        raise HTTPException(status_code=500, detail=str(e))
# ── Helpers ──────────────────────────────────────────────────────────────────


def _chunk_text(text: str, size: int = 800) -> list[str]:
    """Split text into chunks of roughly 'size' characters."""
    paragraphs = text.split("\n")
    chunks = []
    chunk = ""
    for para in paragraphs:
        if len(chunk) + len(para) < size:
            chunk += " " + para
        else:
            if chunk.strip():
                chunks.append(chunk.strip())
            chunk = para
    if chunk.strip():
        chunks.append(chunk.strip())
    return chunks


async def _scrape_url(url: str) -> str:
    """Robust scraper with better Playwright + fallback."""
    html = ""
    logger.info("Scraping URL: %s", url)

    try:
        from playwright.async_api import async_playwright

        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=True,
                args=[
                    "--no-sandbox",
                    "--disable-blink-features=AutomationControlled",
                    "--disable-dev-shm-usage"
                ]
            )
            
            page = await browser.new_page(
                viewport={"width": 1920, "height": 1080},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36"
            )

            # Bypass common bot detection
            await page.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
                Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3]});
            """)

            await page.goto(url, 
                           wait_until="networkidle", 
                           timeout=45000)

            # Extra wait for JS-heavy sites
            await page.wait_for_timeout(5000)

            html = await page.content()
            await browser.close()

            logger.info("Playwright succeeded — HTML length: %d", len(html))

    except Exception as e:
        logger.warning("Playwright failed: %s. Trying HTTPX fallback...", e)
        try:
            import httpx
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.9",
            }
            async with httpx.AsyncClient(timeout=30.0, follow_redirects=True, headers=headers) as client:
                response = await client.get(url)
                response.raise_for_status()
                html = response.text
                logger.info("HTTPX fallback succeeded — HTML length: %d", len(html))
        except Exception as http_e:
            logger.error("Both Playwright and HTTPX failed: %s", http_e)
            raise

    if not html or len(html) < 500:
        raise ValueError("Empty or too small HTML received")

    # ── Clean HTML ─────────────────────────────────────
    soup = BeautifulSoup(html, "html.parser")

    # Remove unwanted tags
    for tag in soup(["script", "style", "noscript", "header", "footer", "nav", "iframe", "svg"]):
        tag.decompose()

    # Get text with better filtering
    lines = []
    for line in soup.get_text(separator="\n").split("\n"):
        cleaned = line.strip()
        if len(cleaned) > 40 and not cleaned.startswith("{") and not cleaned.startswith("http"):
            lines.append(cleaned)

    text = "\n".join(lines)

    if len(text.strip()) < 200:
        logger.warning("Very little clean text extracted: %d chars", len(text))
        # Try a more lenient extraction as last resort
        text = soup.get_text(separator=" ", strip=True)
        text = " ".join([w for w in text.split() if len(w) > 2])

    logger.info("Final extracted text length: %d characters", len(text))
    return text


# In chat.py, replace the _build_prompt function with this:
def _build_prompt(
    system_prompt: str,
    context: str,
    history: str,
    user_message: str,
) -> str:
    parts = []
    
    parts.append("You are a helpful AI assistant that ALWAYS uses the provided context to answer questions.")
    parts.append("")
    
    # Limit context to prevent timeouts
    MAX_CONTEXT_LENGTH = 2000
    
    if context and len(context.strip()) > 50:
        if len(context) > MAX_CONTEXT_LENGTH:
            context = context[:MAX_CONTEXT_LENGTH] + "... [truncated]"
        
        parts.append("=" * 60)
        parts.append("RELEVANT INFORMATION FROM THE WEBSITE (USE THIS TO ANSWER):")
        parts.append("=" * 60)
        parts.append(context)
        parts.append("=" * 60)
        parts.append("")
        parts.append("CRITICAL INSTRUCTIONS:")
        parts.append("1. Read the website information above carefully.")
        parts.append("2. Answer BASED SOLELY on that information.")
        parts.append("3. Be specific and detailed in your answer.")
        parts.append("4. If the information isn't in the context, say so clearly.")
        parts.append("")
    else:
        parts.append("No website content was retrieved for this query.\n")

    if history:
        parts.append("Conversation History:")
        parts.append(history[-1000:])  # Limit history
        parts.append("")

    parts.append(f"User Question: {user_message}")
    parts.append("")
    parts.append("Your Answer:")
    
    return "\n".join(parts)