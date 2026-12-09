"""WhatIf Traffic — Assignment 7, FastAPI + PostgreSQL + SQLAlchemy + Alembic."""
import os
from pathlib import Path
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

from database.session import get_db
from routers import analysis, auth, demands, intersections, live, roads, scenarios

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(
    title="WhatIf Traffic API — Almaty",
    version="5.0.0",
    description=(
        "Midterm edition: JWT authentication and role-based authorization on top of PostgreSQL. "
        "Roads, demands and scenarios remain saved after a server restart. "
        "Live mode uses 2GIS Routing API congestion when DGIS_API_KEY is set; otherwise traffic is synthetic."
    ),
)
# CORS: only needed if the frontend is hosted on another domain. Set ALLOWED_ORIGINS="https://a.com,https://b.com".
origins = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "").split(",") if o.strip()]
if origins:
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["*"], allow_headers=["*"])

for router in (auth.router, intersections.router, roads.router, demands.router, scenarios.router,
               analysis.router, live.router):
    app.include_router(router)

app.mount("/static", StaticFiles(directory=BASE_DIR / "frontend"), name="static")


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(BASE_DIR / "frontend" / "index.html", media_type="text/html")


@app.get("/health", tags=["Health"])
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected", "storage": db.get_bind().dialect.name}
