# backend/app/routers/exports.py
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session
import io, csv
from sqlalchemy import func, case, and_
from datetime import datetime, date as dtdate
from app.db import get_db
from app import models
from app.auth import require_role

router = APIRouter(prefix="/exports", tags=["exports"],
                   dependencies=[Depends(require_role(["faculty","incharge","hod","principal"]))])

def _parse_date(s: str) -> dtdate:
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except Exception:
        raise HTTPException(status_code=400, detail="Dates must be YYYY-MM-DD")

@router.get("/section_consolidated.csv")
def section_consolidated_csv(
    section_id: int = Query(...),
    from_: str = Query(..., alias="from"),
    to: str = Query(...),
    grp: str | None = Query(None, description="Optional: A or B; omit for both"),
    db: Session = Depends(get_db),
):
    d1, d2 = _parse_date(from_), _parse_date(to)

    # Ensure section exists
    section = db.get(models.Section, section_id)
    if not section:
        raise HTTPException(status_code=404, detail="Section not found")

    Student = models.Student
    Enrollment = models.Enrollment
    SessionM = models.AttendanceSession
    Mark = models.AttendanceMark

    # Build base JOINs: Students in section (+ optional group) -> their enrollments
    base = (
        db.query(
            Student.id.label("sid"),
            Student.roll_no,
            Student.name,
            func.coalesce(func.sum(case((Mark.status == "P", 1), else_=0)), 0).label("present"),
            func.coalesce(func.sum(case((Mark.status == "A", 1), else_=0)), 0).label("absent"),
            func.coalesce(func.sum(case((Mark.status == "OD", 1), else_=0)), 0).label("od"),
        )
        .join(Enrollment, Enrollment.student_id == Student.id)
        .outerjoin(
            SessionM,
            and_(
                SessionM.course_id == Enrollment.course_id,
                SessionM.section_id == Enrollment.section_id,
                (SessionM.grp == Enrollment.grp) if grp is None else (SessionM.grp == grp),
                SessionM.date >= d1,
                SessionM.date <= d2,
            ),
        )
        .outerjoin(Mark, and_(Mark.session_id == SessionM.id, Mark.student_id == Student.id))
        .filter(Enrollment.section_id == section_id)
    )
    if grp:
        base = base.filter(Enrollment.grp == grp)

    rows = (
        base.group_by(Student.id, Student.roll_no, Student.name)
            .order_by(Student.roll_no)
            .all()
    )

    buf = io.StringIO(); w = csv.writer(buf)
    w.writerow(["Section", section.name, "From", str(d1), "To", str(d2), "Group", grp or "All"])
    w.writerow([])
    w.writerow(["Roll No", "Name", "Present", "Absent", "OD", "Denominator(P+A)", "Attendance %"])
    for r in rows:
        denom = (r.present or 0) + (r.absent or 0)  # OD excluded from denominator
        pct = (100.0 * r.present / denom) if denom > 0 else ""
        w.writerow([r.roll_no, r.name, r.present, r.absent, r.od, denom, f"{pct:.2f}" if pct != "" else ""])
    return Response(
        buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="section_{section_id}_{d1}_to_{d2}.csv"'},
    )

@router.get("/defaulters.csv")
def defaulters_csv(
    section_id: int = Query(...),
    from_: str = Query(..., alias="from"),
    to: str = Query(...),
    grp: str | None = Query(None),
    threshold: float = Query(75.0, ge=0.0, le=100.0),
    db: Session = Depends(get_db),
):
    d1, d2 = _parse_date(from_), _parse_date(to)
    # Reuse consolidated logic, then filter in Python for clarity
    Student = models.Student
    Enrollment = models.Enrollment
    SessionM = models.AttendanceSession
    Mark = models.AttendanceMark

    base = (
        db.query(
            Student.roll_no,
            Student.name,
            func.coalesce(func.sum(case((Mark.status == "P", 1), else_=0)), 0).label("present"),
            func.coalesce(func.sum(case((Mark.status == "A", 1), else_=0)), 0).label("absent"),
            func.coalesce(func.sum(case((Mark.status == "OD", 1), else_=0)), 0).label("od"),
        )
        .join(Enrollment, Enrollment.student_id == Student.id)
        .outerjoin(
            SessionM,
            and_(
                SessionM.course_id == Enrollment.course_id,
                SessionM.section_id == Enrollment.section_id,
                (SessionM.grp == Enrollment.grp) if grp is None else (SessionM.grp == grp),
                SessionM.date >= d1,
                SessionM.date <= d2,
            ),
        )
        .outerjoin(Mark, and_(Mark.session_id == SessionM.id, Mark.student_id == Student.id))
        .filter(Enrollment.section_id == section_id)
    )
    if grp:
        base = base.filter(Enrollment.grp == grp)

    rows = (
        base.group_by(Student.id, Student.roll_no, Student.name)
            .order_by(Student.roll_no)
            .all()
    )

    buf = io.StringIO(); w = csv.writer(buf)
    w.writerow(["Defaulters (< " + str(threshold) + "%)"])
    w.writerow(["Roll No", "Name", "Present", "Absent", "OD", "Denominator(P+A)", "Attendance %"])
    for r in rows:
        denom = (r.present or 0) + (r.absent or 0)
        pct = (100.0 * r.present / denom) if denom > 0 else None
        if pct is not None and pct < threshold:
            w.writerow([r.roll_no, r.name, r.present, r.absent, r.od, denom, f"{pct:.2f}"])
    return Response(
        buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="defaulters_{section_id}_{d1}_to_{d2}.csv"'},
    )

@router.get("/session.csv")
def session_csv(session_id: int = Query(...), db: Session = Depends(get_db)):
    sess = db.get(models.AttendanceSession, session_id)
    if not sess:
        raise HTTPException(status_code=404, detail="Session not found")

    # roster + status
    Student = models.Student
    Enrollment = models.Enrollment
    AttendanceMark = models.AttendanceMark
    q = (
        db.query(
            Student.roll_no, Student.name, AttendanceMark.status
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

    buf = io.StringIO(); w = csv.writer(buf)
    w.writerow(["Roll No","Name","Status"])   # Status: P/A/OD/blank
    for r in q.all():
        w.writerow([r.roll_no, r.name, r.status or ""])
    return Response(
        buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="session_{session_id}.csv"'},
    )
