from fastapi import APIRouter, Depends, Query, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session
from sqlalchemy import func, case
from datetime import datetime, date as dtdate
import io, csv
from typing import Optional, List, Dict, Any

from app.db import get_db
from app import models
from app.schemas import CourseAgg, DeptAgg, TotalsAgg
from app.auth import require_role
router = APIRouter(prefix="/analytics", tags=["analytics"], dependencies=[Depends(require_role(["hod","principal", "incharge"]))])


# router = APIRouter(prefix="/analytics", tags=["analytics"])

def _d(s: str) -> dtdate:
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except Exception:
        raise HTTPException(status_code=400, detail="Dates must be YYYY-MM-DD")
    
@router.get("/section/course_pct", dependencies=[Depends(require_role(["incharge","hod","principal","faculty"]))])
def section_course_pct(
    section_id: int = Query(...),
    from_: str = Query(..., alias="from"),
    to: str = Query(...),
    grp: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    d1, d2 = _d(from_), _d(to)
    if not db.get(models.Section, section_id):
        raise HTTPException(status_code=404, detail="Section not found")

    Sess = models.AttendanceSession
    Mark = models.AttendanceMark
    Course = models.Course

    q = (
        db.query(
            Course.code.label("course_code"),
            Course.name.label("course_name"),
            func.coalesce(func.sum(case((Mark.status == "P", 1), else_=0)), 0).label("present"),
            func.coalesce(func.sum(case((Mark.status == "A", 1), else_=0)), 0).label("absent"),
            func.coalesce(func.sum(case((Mark.status == "OD", 1), else_=0)), 0).label("od"),
        )
        .select_from(Sess)
        .outerjoin(Course, Course.id == Sess.course_id)
        .outerjoin(Mark, Mark.session_id == Sess.id)
        .filter(Sess.section_id == section_id, Sess.date >= d1, Sess.date <= d2)
        .filter(Sess.grp == grp if grp else True)
        .group_by(Sess.course_id, Course.code, Course.name)
        .order_by(Course.code.is_(None), Course.code)
    )

    out = []
    for r in q.all():
        denom = (r.present or 0) + (r.absent or 0)  # OD excluded
        pct = (100.0 * (r.present or 0) / denom) if denom else 0.0
        out.append({
            "course_code": r.course_code or "Unknown",
            "course_name": r.course_name or "(no course linked)",
            "present": int(r.present or 0),
            "absent": int(r.absent or 0),
            "od": int(r.od or 0),
            "denominator": int(denom),
            "pct": round(pct, 2),
        })
    return out


@router.get("/section/daily")
def section_daily_trend(
    section_id: int = Query(...),
    from_: str = Query(..., alias="from"),
    to: str = Query(...),
    grp: Optional[str] = Query(None),
    db: Session = Depends(get_db),
) -> List[Dict[str, Any]]:
    d1, d2 = _d(from_), _d(to)
    if not db.get(models.Section, section_id):
        raise HTTPException(status_code=404, detail="Section not found")

    Sess = models.AttendanceSession
    Mark = models.AttendanceMark

    q = (
        db.query(
            Sess.date,
            func.count(func.distinct(Sess.id)).label("sessions"),
            func.coalesce(func.sum(case((Mark.status=="P",1), else_=0)),0).label("present"),
            func.coalesce(func.sum(case((Mark.status=="A",1), else_=0)),0).label("absent"),
            func.coalesce(func.sum(case((Mark.status=="OD",1), else_=0)),0).label("od"),
            func.count(Mark.id).label("marks"),
        )
        .select_from(Sess)            # 👈 add this
        .outerjoin(Mark, Mark.session_id == Sess.id)
        .filter(Sess.section_id == section_id, Sess.date >= d1, Sess.date <= d2)
        .filter(Sess.grp == grp if grp else True)
        .group_by(Sess.date)
        .order_by(Sess.date)
    )

    out = []
    for r in q.all():
        denom = int((r.present or 0) + (r.absent or 0))
        pct = (100.0 * (r.present or 0) / denom) if denom else None
        out.append({
            "date": str(r.date),
            "sessions": int(r.sessions or 0),
            "present": int(r.present or 0),
            "absent": int(r.absent or 0),
            "od": int(r.od or 0),
            "marks": int(r.marks or 0),
            "pct": round(pct, 2) if pct is not None else None,
        })
    return out

def _range(frm: str | None, to: str | None):
    if frm:
        f = datetime.strptime(frm, "%Y-%m-%d").date()
    else:
        f = dtdate.today().replace(day=1)
    t = datetime.strptime(to, "%Y-%m-%d").date() if to else dtdate.today()
    return f, t

@router.get("/departments", response_model=list[str])
def departments(db: Session = Depends(get_db)):
    rows = db.query(models.Section.dept).distinct().order_by(models.Section.dept).all()
    return [r[0] for r in rows if r[0]]

@router.get("/section", response_model=dict)
def section_summary(section_id: int,
                    frm: str | None = None, to: str | None = None,
                    db: Session = Depends(get_db)):
    if not db.get(models.Section, section_id):
        raise HTTPException(status_code=404, detail="Section not found")
    f, t = _range(frm, to)
    M, S, C = models.AttendanceMark, models.AttendanceSession, models.Course
    q = (
        db.query(
            C.id, C.code, C.name,
            func.sum(case((M.status == "P", 1), else_=0)).label("p"),
            func.sum(case((M.status == "A", 1), else_=0)).label("a"),
            func.sum(case((M.status == "OD", 1), else_=0)).label("od"),
        )
        .join(S, S.id == M.session_id)
        .join(C, C.id == S.course_id)
        .filter(S.section_id == section_id, S.date >= f, S.date <= t)
        .group_by(C.id, C.code, C.name)
        .order_by(C.code)
    )
    items: list[CourseAgg] = []
    tp = ta = tod = 0
    for r in q.all():
        p, a, od = int(r.p or 0), int(r.a or 0), int(r.od or 0)
        denom = p + a
        pct = round((p/denom*100.0), 2) if denom > 0 else 0.0
        items.append(CourseAgg(course_id=r.id, course_code=r.code, course_name=r.name,
                               present=p, absent=a, od=od, attendance_pct=pct))
        tp += p; ta += a; tod += od
    denom = tp + ta
    totals = TotalsAgg(present=tp, absent=ta, od=tod,
                       attendance_pct=round((tp/denom*100.0),2) if denom>0 else 0.0)
    return {"totals": totals.model_dump(), "by_course": [i.model_dump() for i in items]}

@router.get("/department", response_model=dict)
def department_summary(dept: str,
                       frm: str | None = None, to: str | None = None,
                       db: Session = Depends(get_db)):
    f, t = _range(frm, to)
    M, S, C, Sec = models.AttendanceMark, models.AttendanceSession, models.Course, models.Section
    q = (
        db.query(
            C.id, C.code, C.name,
            func.sum(case((M.status == "P", 1), else_=0)).label("p"),
            func.sum(case((M.status == "A", 1), else_=0)).label("a"),
            func.sum(case((M.status == "OD", 1), else_=0)).label("od"),
        )
        .join(S, S.id == M.session_id)
        .join(C, C.id == S.course_id)
        .join(Sec, Sec.id == S.section_id)
        .filter(Sec.dept == dept, S.date >= f, S.date <= t)
        .group_by(C.id, C.code, C.name)
        .order_by(C.code)
    )
    items: list[CourseAgg] = []
    tp = ta = tod = 0
    for r in q.all():
        p, a, od = int(r.p or 0), int(r.a or 0), int(r.od or 0)
        denom = p + a
        pct = round((p/denom*100.0), 2) if denom > 0 else 0.0
        items.append(CourseAgg(course_id=r.id, course_code=r.code, course_name=r.name,
                               present=p, absent=a, od=od, attendance_pct=pct))
        tp += p; ta += a; tod += od
    denom = tp + ta
    totals = TotalsAgg(present=tp, absent=ta, od=tod,
                       attendance_pct=round((tp/denom*100.0),2) if denom>0 else 0.0)
    return {"dept": dept, "totals": totals.model_dump(), "by_course": [i.model_dump() for i in items]}

@router.get("/institution", response_model=dict)
def institution_summary(frm: str | None = None, to: str | None = None,
                        db: Session = Depends(get_db)):
    f, t = _range(frm, to)
    M, S, Sec = models.AttendanceMark, models.AttendanceSession, models.Section
    # per-dept totals
    q = (
        db.query(
            Sec.dept,
            func.sum(case((M.status == "P", 1), else_=0)).label("p"),
            func.sum(case((M.status == "A", 1), else_=0)).label("a"),
            func.sum(case((M.status == "OD", 1), else_=0)).label("od"),
        )
        .join(S, S.id == M.session_id)
        .join(Sec, Sec.id == S.section_id)
        .filter(S.date >= f, S.date <= t)
        .group_by(Sec.dept)
        .order_by(Sec.dept)
    )
    per_dept: list[DeptAgg] = []
    tp = ta = tod = 0
    for r in q.all():
        p, a, od = int(r.p or 0), int(r.a or 0), int(r.od or 0)
        denom = p + a
        pct = round((p/denom*100.0), 2) if denom > 0 else 0.0
        per_dept.append(DeptAgg(dept=r.dept or "", present=p, absent=a, od=od, attendance_pct=pct))
        tp += p; ta += a; tod += od
    denom = tp + ta
    totals = TotalsAgg(present=tp, absent=ta, od=tod,
                       attendance_pct=round((tp/denom*100.0),2) if denom>0 else 0.0)
    return {"totals": totals.model_dump(), "by_dept": [d.model_dump() for d in per_dept]}

# --- CSV exports ---

@router.get("/department.csv")
def department_csv(dept: str, frm: str | None = None, to: str | None = None,
                   db: Session = Depends(get_db)):
    data = department_summary(dept, frm, to, db)  # reuse
    buf = io.StringIO(); w = csv.writer(buf)
    w.writerow(["Course Code", "Course Name", "Present", "Absent", "OD", "Attendance %"])
    for c in data["by_course"]:
        w.writerow([c["course_code"], c["course_name"], c["present"], c["absent"], c["od"], c["attendance_pct"]])
    return Response(buf.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="dept_{dept}.csv"'})

@router.get("/institution.csv")
def institution_csv(frm: str | None = None, to: str | None = None, db: Session = Depends(get_db)):
    data = institution_summary(frm, to, db)
    buf = io.StringIO(); w = csv.writer(buf)
    w.writerow(["Department", "Present", "Absent", "OD", "Attendance %"])
    for d in data["by_dept"]:
        w.writerow([d["dept"], d["present"], d["absent"], d["od"], d["attendance_pct"]])
    return Response(buf.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": 'attachment; filename="institution.csv"'})
