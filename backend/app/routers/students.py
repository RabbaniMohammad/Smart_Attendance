# top of file
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session
from datetime import datetime, date as dtdate
from typing import List, Optional
from pydantic import BaseModel
from app.db import get_db
from app import models, schemas
from app.auth import require_role
from sqlalchemy import func, case, and_

router = APIRouter(prefix="/students", tags=["students"])

def _current_username(request: Request) -> str:  # <-- typed Request
    auth = request.headers.get("authorization") or request.headers.get("Authorization")
    if not auth or not auth.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated")
    from jose import jwt
    from app.auth import SECRET_KEY, ALGORITHM
    token = auth.split(" ", 1)[1]
    payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    return payload.get("sub") or ""

# ---- New payload model ----
class StudentCreate(BaseModel):
    roll_no: str
    name: str
    section_id: int
    enroll: bool = True  # auto-enroll into section's courses

class StudentCourseSummary(BaseModel):
    course_id: int
    course_code: str
    course_name: str
    present: int
    absent: int
    od: int
    attendance_pct: float

class StudentSummaryOut(BaseModel):
    student_id: int
    roll_no: str
    name: str
    from_date: dtdate          # <-- was datetime
    to_date: dtdate            # <-- was datetime
    totals: dict
    by_course: List[StudentCourseSummary]

# ---- New endpoint: create student (faculty/incharge/hod/principal) ----
@router.post("", response_model=schemas.StudentOut,
             dependencies=[Depends(require_role(["faculty", "incharge", "hod", "principal"]))])
def create_student(payload: StudentCreate, db: Session = Depends(get_db)):
    # unique roll check
    exists = db.query(models.Student).filter(models.Student.roll_no == payload.roll_no).first()
    if exists:
        raise HTTPException(status_code=409, detail="Roll number already exists")

    section = db.get(models.Section, payload.section_id)
    if not section:
        raise HTTPException(status_code=404, detail="Section not found")

    # create student
    st = models.Student(
        roll_no=payload.roll_no.strip(),
        name=payload.name.strip(),
        section_id=payload.section_id,
    )
    db.add(st)
    db.flush()  # get st.id

    # auto-enroll into all courses scheduled for this section (distinct by course_id)
    if payload.enroll:
        Slot = models.TimetableSlot
        Enrollment = models.Enrollment

        # Distinct (course_id, grp) pairs scheduled for this section
        pairs = (
            db.query(Slot.course_id, Slot.grp)
            .filter(Slot.section_id == payload.section_id)
            .distinct()
            .all()
        )

        for cid, g in pairs:
            if cid is None:
                continue
            grp = g or "A"  # fallback if grp is NULL in slots
            # Avoid duplicates
            already = (
                db.query(Enrollment)
                .filter(
                    Enrollment.student_id == st.id,
                    Enrollment.course_id == cid,
                    Enrollment.section_id == payload.section_id,
                    Enrollment.grp == grp,
                )
                .first()
            )
            if not already:
                db.add(
                    Enrollment(
                        student_id=st.id,
                        course_id=cid,
                        section_id=payload.section_id,  # <-- REQUIRED
                        grp=grp,                         # <-- honor A/B split
                    )
                )

    db.commit()
    db.refresh(st)
    return st

@router.get(
    "/me/summary",
    response_model=StudentSummaryOut,
    dependencies=[Depends(require_role(["student"]))],
)
def my_summary(
    request: Request,                         # <-- typed Request so FastAPI injects it
    db: Session = Depends(get_db),
    from_: str = Query(..., alias="from"),
    to: str = Query(...),
):
    username = _current_username(request)

    # Find the student row:
    st = db.query(models.Student).filter(models.Student.roll_no == username).first()
    if not st:
        # fallback: some signups used a different username; try matching by name
        st = db.query(models.Student).filter(models.Student.name == username).first()
    if not st:
        raise HTTPException(status_code=404, detail="Student record not found for your account")

    d1 = datetime.strptime(from_, "%Y-%m-%d").date()
    d2 = datetime.strptime(to, "%Y-%m-%d").date()

    Enr = models.Enrollment
    Sess = models.AttendanceSession
    Mark = models.AttendanceMark
    Course = models.Course

    q = (
        db.query(
            Course.id, Course.code, Course.name,
            func.coalesce(func.sum(case((Mark.status == "P", 1), else_=0)), 0),
            func.coalesce(func.sum(case((Mark.status == "A", 1), else_=0)), 0),
            func.coalesce(func.sum(case((Mark.status == "OD", 1), else_=0)), 0),
        )
        .join(Enr, Enr.course_id == Course.id)
        .outerjoin(Sess, and_(
            Sess.course_id == Enr.course_id,
            Sess.section_id == Enr.section_id,
            Sess.grp == Enr.grp,
            Sess.date >= d1, Sess.date <= d2,
        ))
        .outerjoin(Mark, and_(Mark.session_id == Sess.id, Mark.student_id == st.id))
        .filter(Enr.student_id == st.id)
        .group_by(Course.id, Course.code, Course.name)
    )

    by_course: List[StudentCourseSummary] = []
    totP = totA = totOD = 0
    for cid, ccode, cname, P, A, OD in q.all():
        P = P or 0; A = A or 0; OD = OD or 0
        denom = P + A
        pct = float(P) / denom * 100 if denom else 0.0
        by_course.append(StudentCourseSummary(
            course_id=cid, course_code=ccode, course_name=cname,
            present=P, absent=A, od=OD, attendance_pct=round(pct, 2),
        ))
        totP += P; totA += A; totOD += OD

    totals = {"present": totP, "absent": totA, "od": totOD, "denominator": totP + totA}
    return StudentSummaryOut(
        student_id=st.id,
        roll_no=st.roll_no,
        name=st.name,
        from_date=d1,     # dtdate -> matches model
        to_date=d2,
        totals=totals,
        by_course=by_course,
    )
