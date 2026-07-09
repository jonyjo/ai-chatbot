"""
Legacy entry point — kept for backward compatibility.

The app has been restructured into the `app/` package.
Use one of these instead:

    # Option 1: python run.py
    # Option 2: uvicorn app.main:app --reload
    # Option 3: python -m app.main

This file re-exports the app so `uvicorn main:app` still works.
"""

from app.main import app  # noqa: F401

if __name__ == "__main__":
    from run import main
    main()