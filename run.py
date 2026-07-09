"""
Entry point — run the server with `python run.py`.

Equivalent to: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
"""

import uvicorn

from app.config import get_settings


def main():
    settings = get_settings()
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower(),
    )


if __name__ == "__main__":
    main()
