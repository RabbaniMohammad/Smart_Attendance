from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Literal
from datetime import datetime
from pydantic import BaseModel
from app.db import get_db
from app import models
from app.auth import require_role

# router = APIRouter(prefix="/sessions", tags=["marks"])
router = APIRouter(prefix="/sessions", tags=["marks"], dependencies=[Depends(require_role(["faculty"]))])

class RosterItemOut(BaseModel):
    student_id: int
    roll_no: str
    name: str
    mark_id: int | None = None
    status: Literal["P","A","OD"] | None = None

@router.get("/{session_id}/roster", response_model=List[RosterItemOut])
def get_roster(session_id: int, db: Session = Depends(get_db)):
    sess = db.get(models.AttendanceSession, session_id)
    if not sess:
        raise HTTPException(status_code=404, detail="Session not found")

    Student = models.Student
    Enrollment = models.Enrollment
    AttendanceMark = models.AttendanceMark

    q = (
        db.query(
            Student.id.label("student_id"),
            Student.roll_no,
            Student.name,
            AttendanceMark.id.label("mark_id"),
            AttendanceMark.status.label("status"),
        )
        .join(Enrollment, Enrollment.student_id == Student.id)
        .filter(
            Enrollment.course_id == sess.course_id,
            Enrollment.section_id == sess.section_id,
            Enrollment.grp == sess.grp,
        )
        .outerjoin(
            AttendanceMark,
            (AttendanceMark.session_id == sess.id) & (AttendanceMark.student_id == Student.id),
        )
        .order_by(Student.roll_no)
    )
    return [RosterItemOut(**dict(r._mapping)) for r in q.all()]

class BulkUpdate(BaseModel):
    student_id: int
    status: Literal["P","A","OD"]

class BulkMarkRequest(BaseModel):
    mark_all_present: bool = False
    updates: list[BulkUpdate] = []

class BulkMarkResult(BaseModel):
    created: int
    updated: int

@router.post("/{session_id}/marks/bulk", response_model=BulkMarkResult)
def bulk_mark(session_id: int, body: BulkMarkRequest, db: Session = Depends(get_db)):
    sess = db.get(models.AttendanceSession, session_id)
    if not sess:
        raise HTTPException(status_code=404, detail="Session not found")

    enrolled_ids = [
        sid for (sid,) in db.query(models.Student.id)
            .join(models.Enrollment, models.Enrollment.student_id == models.Student.id)
            .filter(
                models.Enrollment.course_id == sess.course_id,
                models.Enrollment.section_id == sess.section_id,
                models.Enrollment.grp == sess.grp,
            ).all()
    ]

    created = updated = 0
    logs: list[models.AuditLog] = []

    def log_change(sid: int, old: str | None, new: str):
        logs.append(models.AuditLog(
            session_id=sess.id, student_id=sid, old_status=old, new_status=new, marked_by="faculty"
        ))

    # mark_all_present
    if body.mark_all_present:
        for sid in enrolled_ids:
            mark = db.query(models.AttendanceMark).filter_by(session_id=sess.id, student_id=sid).first()
            if not mark:
                db.add(models.AttendanceMark(session_id=sess.id, student_id=sid, status="P", marked_by="faculty"))
                created += 1
                log_change(sid, None, "P")
            elif mark.status != "P":
                old = mark.status
                mark.status = "P"
                updated += 1
                log_change(sid, old, "P")

    # explicit updates
    for u in body.updates:
        if u.student_id not in enrolled_ids:
            continue
        mark = db.query(models.AttendanceMark).filter_by(session_id=sess.id, student_id=u.student_id).first()
        if not mark:
            db.add(models.AttendanceMark(session_id=sess.id, student_id=u.student_id, status=u.status, marked_by="faculty"))
            created += 1
            log_change(u.student_id, None, u.status)
        elif mark.status != u.status:
            old = mark.status
            mark.status = u.status
            updated += 1
            log_change(u.student_id, old, u.status)

    # commit marks + logs
    for L in logs: db.add(L)
    db.commit()
    return BulkMarkResult(created=created, updated=updated)

class AuditLogOut(BaseModel):
    student_id: int
    old_status: str | None
    new_status: str
    marked_by: str
    marked_at: datetime
    class Config: from_attributes = True

@router.get("/{session_id}/audit", response_model=List[AuditLogOut])
def session_audit(session_id: int, db: Session = Depends(get_db)):
    rows = (db.query(models.AuditLog)
              .filter(models.AuditLog.session_id == session_id)
              .order_by(models.AuditLog.marked_at.asc(), models.AuditLog.id.asc())
              .all())
    return rows

@router.get("/{session_id}/logs", response_model=list[AuditLogOut])
def session_logs(session_id: int, db: Session = Depends(get_db)):
    return session_audit(session_id, db)