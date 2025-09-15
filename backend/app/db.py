# backend/app/db.py
import pathlib
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

BASE_DIR = pathlib.Path(__file__).resolve().parent.parent  # backend/
DB_FILE = BASE_DIR / "smart_attendance.db"
DATABASE_URL = f"sqlite:///{DB_FILE}"  # absolute path

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

class Base(DeclarativeBase):
    pass

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
