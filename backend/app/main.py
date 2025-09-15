# backend/app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import exports 

# 1) Import DB + MODELS BEFORE create_all()
from app.db import Base, engine
from app import models  # <-- THIS must be above the startup create_all

# 2) Routers
from app.routers import (
    auth, timetable, enrollments, sessions, admin, marks, students, incharge, analytics
)

app = FastAPI(title="Smart Attendance API")

# CORS (dev)
origins = ["http://localhost:5173","http://127.0.0.1:5173"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # or ["*"] for quick local tests
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health(): return {"status": "ok"}

# 3) Create tables on startup
@app.on_event("startup")
def _create_tables_if_missing():
    Base.metadata.create_all(bind=engine)

# 4) Optional: quick DB debug
from sqlalchemy import inspect
@app.get("/_debug/db")
def _debug_db():
    insp = inspect(engine)
    return {"url": str(engine.url), "tables": insp.get_table_names()}

# 5) Include routers
app.include_router(auth.router)
app.include_router(timetable.router)
app.include_router(enrollments.router)
app.include_router(sessions.router)
app.include_router(admin.router)
app.include_router(marks.router)
app.include_router(students.router)
app.include_router(incharge.router)
app.include_router(analytics.router)
app.include_router(exports.router)
