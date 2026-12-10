"""
Entrypoint shim — keeps `uvicorn main:app` (root Procfile, docs) working.
The application itself lives in app/main.py.
"""

from app.main import app  # noqa: F401

if __name__ == "__main__":
    import uvicorn
    from app.core.config import PORT

    uvicorn.run(app, host="0.0.0.0", port=PORT)
