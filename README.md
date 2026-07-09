# 🤖 AI Chatbot

A scalable, extensible RAG-powered AI chatbot with a drop-in embeddable widget.

## Features

- **Pluggable LLM backends** — Ollama, OpenAI, or any OpenAI-compatible API
- **RAG-powered** — ChromaDB vector search for context-aware responses
- **Streaming responses** — Real-time token-by-token output
- **Embeddable widget** — Drop a single `<script>` tag into any website
- **Shadow DOM** — Widget CSS never conflicts with your site
- **Session management** — Persistent chat history with sliding window
- **Fully configurable** — Everything via `.env` or environment variables

## Quick Start

```bash
py -3.14 -m venv venv

.\venv\Scripts\Activate


# 1. Clone and install
pip install -r requirements.txt

# 2. Copy and edit config
cp .env.example .env

# 3. Run the server
python run.py
```

The API will be available at `http://localhost:8000`.

## Embed on Any Website

Add this single line to your HTML:

```html
<script
  src="https://your-domain.com/widget/chatbot.js"
  data-api-url="https://your-api.com"
  data-title="Support Bot"
  data-theme="dark"
  data-primary-color="#6C5CE7"
></script>
```

### Widget Options

| Attribute | Default | Description |
|---|---|---|
| `data-api-url` | `http://localhost:8000` | Backend API endpoint |
| `data-title` | `AI Assistant` | Chat window title |
| `data-theme` | `dark` | `dark` or `light` |
| `data-position` | `right` | `right` or `left` |
| `data-primary-color` | `#6C5CE7` | Accent color (hex) |
| `data-session-id` | auto-generated | Fixed session identifier |

## API Endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/chat-stream` | Stream a chat response |
| `GET` | `/health` | Health check |
| `GET` | `/sessions` | List active sessions |
| `DELETE` | `/sessions/{id}` | Clear a session |

## Project Structure

```
ai-chatbot/
├── app/
│   ├── __init__.py          # Package version
│   ├── main.py              # App factory + lifespan
│   ├── config.py            # Pydantic Settings (.env driven)
│   ├── models.py            # Request/Response schemas
│   ├── routes/
│   │   └── chat.py          # API endpoints
│   ├── services/
│   │   ├── llm.py           # LLM provider abstraction
│   │   ├── rag.py           # RAG retrieval service
│   │   ├── history.py       # Chat history store
│   │   └── embeddings.py    # Embedding model wrapper
│   └── utils/
│       └── logging.py       # Structured logging
├── widget/
│   └── chatbot.js           # Embeddable widget
├── ingest.py                # Document ingestion script
├── run.py                   # Entry point
├── .env.example             # Config template
└── requirements.txt
```

## Configuration

Copy `.env.example` to `.env` and edit:

```bash
# Switch to OpenAI
LLM_PROVIDER=openai
LLM_MODEL=gpt-4
LLM_BASE_URL=https://api.openai.com
OPENAI_API_KEY=sk-...

# Customize the persona
SYSTEM_PROMPT=You are a friendly support agent for Acme Corp.
```

## Ingest Documents

```bash
# From a URL (uses Playwright to crawl)
python ingest.py https://your-docs-site.com

# Or use rag.py for manual document insertion
python rag.py
```

## Development

```bash
# Run with hot reload
DEBUG=true python run.py

# Or directly with uvicorn
uvicorn app.main:app --reload
```
