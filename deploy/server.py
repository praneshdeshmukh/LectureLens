"""Serve the compiled UI and unchanged API from one origin."""
from pathlib import Path
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from api.main import app as backend

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/api", backend)
app.mount("/", StaticFiles(directory=Path(__file__).resolve().parents[1] / "web", html=True))
