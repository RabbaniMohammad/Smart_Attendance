# backend/app/routers/sessions.py
from datetime import date, datetime
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import List

from app.db import get_db
from app import models
from app.schemas import SessionOut, SectionOut

router = APIRouter(prefix="/sections", tags=["sessions"])

@router.get("", response_model=List[SectionOut])
def list_sections(db: Session = Depends(get_db)):
    return db.query(models.Section).order_by(models.Section.id).all()

@router.get("/{section_id}/sessions", response_model=List[SessionOut])
def list_sessions(
    section_id: int,
    date_str: str | None = Query(None, description="YYYY-MM-DD (defaults to today)"),
    date: str | None = Query(None),  # <— alias
    db: Session = Depends(get_db),
):
    ds = date or date_str
    target_date = (datetime.strptime(ds, "%Y-%m-%d").date() if ds else datetime.today().date())
    q = (db.query(models.AttendanceSession)
           .filter(models.AttendanceSession.section_id == section_id,
                   models.AttendanceSession.date == target_date)
           .order_by(models.AttendanceSession.id))
    return q.all()

