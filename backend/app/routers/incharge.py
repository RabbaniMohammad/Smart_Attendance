# backend/app/routers/incharge.py
from fastapi import APIRouter, Depends, Query, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session
from sqlalchemy import func, case
from datetime import datetime, date as dtdate
import io, csv


from app.db import get_db
from app import models
from app.schemas import DefaulterItem
from app.auth import require_role

# router = APIRouter(prefix="/incharge", tags=["incharge"])
router = APIRouter(prefix="/incharge", tags=["incharge"], dependencies=[Depends(require_role(["incharge","hod","principal"]))])

def _range(frm: str | None, to: str | None):
    if frm:
        from_date = datetime.strptime(frm, "%Y-%m-%d").date()
    else:
        from_date = dtdate.today().replace(day=1)
    to_date = datetime.strptime(to, "%Y-%m-%d").date() if to else dtdate.today()
    return from_date, to_date

def _defaulters(db: Session, section_id: int, from_date, to_date, threshold: int):
    S = models.AttendanceSession
    M = models.AttendanceMark
    Stu = models.Student

    q = (
        db.query(
            Stu.id.label("student_id"),
            Stu.roll_no,
            Stu.name,
            func.sum(case((M.status == "P", 1), else_=0)).label("present"),
            func.sum(case((M.status == "A", 1), else_=0)).label("absent"),
            func.sum(case((M.status == "OD", 1), else_=0)).label("od"),
        )
        .join(S, S.id == M.session_id)
        .join(Stu, Stu.id == M.student_id)
        .filter(S.section_id == section_id, S.date >= from_date, S.date <= to_date)
        .group_by(Stu.id, Stu.roll_no, Stu.name)
        .order_by(Stu.roll_no)
    )

    data: list[DefaulterItem] = []
    for r in q.all():
        p, a, od = int(r.present or 0), int(r.absent or 0), int(r.od or 0)
        denom = p + a  # exclude OD
        pct = round((p / denom * 100.0), 2) if denom > 0 else 0.0
        item = DefaulterItem(
            student_id=r.student_id, roll_no=r.roll_no, name=r.name,
            present=p, absent=a, od=od, attendance_pct=pct
        )
        if pct < threshold:
            data.append(item)
    return data

@router.get("/defaulters", response_model=list[DefaulterItem])
def defaulters(
    section_id: int,
    frm: str | None = Query(None, description="YYYY-MM-DD (default: first of month)"),
    to: str | None = Query(None, description="YYYY-MM-DD (default: today)"),
    threshold: int = Query(75, ge=0, le=100),
    db: Session = Depends(get_db),
):
    # quick section existence check
    if not db.get(models.Section, section_id):
        raise HTTPException(status_code=404, detail="Section not found")
    from_date, to_date = _range(frm, to)
    return _defaulters(db, section_id, from_date, to_date, threshold)

@router.get("/defaulters.csv")
def defaulters_csv(
    section_id: int,
    frm: str | None = None,
    to: str | None = None,
    threshold: int = 75,
    db: Session = Depends(get_db),
):
    if not db.get(models.Section, section_id):
        raise HTTPException(status_code=404, detail="Section not found")
    from_date, to_date = _range(frm, to)
    rows = _defaulters(db, section_id, from_date, to_date, threshold)

    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Roll No", "Name", "Present", "Absent", "OD", "Attendance %"])
    for r in rows:
        w.writerow([r.roll_no, r.name, r.present, r.absent, r.od, r.attendance_pct])
    csv_bytes = buf.getvalue().encode("utf-8")
    return Response(
        content=csv_bytes,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="defaulters_{section_id}.csv"'},
    )
