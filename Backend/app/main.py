import sys

# Several astrology calculation modules (e.g. tajik_varshphal/core/varshesh.py)
# print unicode characters (→, °, etc.) unconditionally during report
# generation. On Windows, stdout defaults to the legacy cp1252 console codepage,
# which can't encode them and crashes report generation with
# UnicodeEncodeError. Force UTF-8 with a safe fallback here, once, before any of
# those modules are imported or run (including inside the asyncio.to_thread
# background report-generation path, since stdout is process-global and this
# applies to all threads).
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import traceback
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import CORS_ORIGINS, PORT
from app.api.routes import auth, chat, consultations, geocode, health, payments, reports, trading
from app.db import mysql
from app.services import report_jobs


@asynccontextmanager
async def lifespan(_app: FastAPI):
    mysql.get_engine()  # created from MYSQL_URL unless already initialised (tests)
    # Paid orders whose report didn't finish before a restart are picked up again.
    try:
        await report_jobs.resume_unfinished()
    except Exception:
        traceback.print_exc()
    yield
    await mysql.dispose()


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,  # Allow credentials for JWT tokens
    allow_methods=["*"],
    allow_headers=["*"],
)


# Global exception handler to ensure CORS headers are always sent
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    print(f"Error: {exc}")
    print(traceback.format_exc())
    return JSONResponse(
        status_code=500,
        content={"detail": str(exc)},
    )


for module in (health, auth, payments, consultations, reports, geocode, trading, chat):
    app.include_router(module.router)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=PORT)
