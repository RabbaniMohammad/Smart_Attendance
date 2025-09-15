# backend/app/routers/admin.py
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from datetime import date as dtdate, datetime, time as dtime
from app.db import get_db
from app import models

router = APIRouter(prefix="/admin", tags=["admin"])

@router.post("/generate_sessions")
def generate_sessions(
    date: str | None = Query(None, description="YYYY-MM-DD (defaults to today)"),
    db: Session = Depends(get_db),
):
    """
    Create AttendanceSession rows for the given calendar date
    by expanding matching TimetableSlot entries (day_of_week match).
    """
    target_date = datetime.strptime(date, "%Y-%m-%d").date() if date else dtdate.today()
    dow = target_date.weekday()  # 0=Mon ... 6=Sun

    slots = db.query(models.TimetableSlot).filter(models.TimetableSlot.day_of_week == dow).all()
    created = 0
    for slot in slots:
        exists = (
            db.query(models.AttendanceSession)
              .filter_by(course_id=slot.course_id,
                         section_id=slot.section_id,
                         slot_id=slot.id,
                         date=target_date)
              .first()
        )
        if not exists:
            sess = models.AttendanceSession(
                course_id=slot.course_id,
                section_id=slot.section_id,
                slot_id=slot.id,
                date=target_date,
                grp=slot.grp,
                created_by="system",
            )
            db.add(sess)
            created += 1
    db.commit()
    return {"date": str(target_date), "created_sessions": created}

@router.post("/seed_demo")
def seed_demo(db: Session = Depends(get_db)):
    # Section
    section = db.query(models.Section).filter_by(name="CS-A").first()
    if not section:
        section = models.Section(name="CS-A", dept="CS")
        db.add(section); db.flush()

    # Course
    course = db.query(models.Course).filter_by(code="DS101").first()
    if not course:
        course = models.Course(code="DS101", name="Data Science I", dept="CS", has_lab=0)
        db.add(course); db.flush()

    # Students + enrollments (group A)
    for i in range(1, 11):
        roll = f"S{i:03d}"
        st = db.query(models.Student).filter_by(roll_no=roll).first()
        if not st:
            st = models.Student(roll_no=roll, name=f"Student {i}", section_id=section.id)
            db.add(st); db.flush()
        enr = (db.query(models.Enrollment)
                 .filter_by(student_id=st.id, course_id=course.id, section_id=section.id, grp="A")
                 .first())
        if not enr:
            db.add(models.Enrollment(student_id=st.id, course_id=course.id, section_id=section.id, grp="A"))

    # A Monday 09:00 timetable slot (group A)
    slot = (db.query(models.TimetableSlot)
              .filter_by(course_id=course.id, section_id=section.id,
                         day_of_week=0, start_time=dtime(9,0), grp="A")
              .first())
    if not slot:
        slot = models.TimetableSlot(
            course_id=course.id, section_id=section.id,
            day_of_week=0, start_time=dtime(9,0), end_time=dtime(10,0),
            room="R101", grp="A"
        )
        db.add(slot)

    db.commit()
    return {"ok": True, "section_id": section.id, "course_id": course.id}

@router.post("/create_session")
def create_session(
    section_name: str = Query(...),
    course_code: str = Query(...),
    date: str = Query(..., description="YYYY-MM-DD"),
    group: str = Query("A"),
    start: str = Query("09:00"),
    db: Session = Depends(get_db),
):
    tgt_date = datetime.strptime(date, "%Y-%m-%d").date()
    start_t = datetime.strptime(start, "%H:%M").time()

    section = db.query(models.Section).filter_by(name=section_name).first()
    course = db.query(models.Course).filter_by(code=course_code).first()
    if not section or not course:
        raise HTTPException(status_code=400, detail="Unknown section or course")

    slot = (db.query(models.TimetableSlot)
              .filter_by(course_id=course.id, section_id=section.id, start_time=start_t, grp=group)
              .first())
    if not slot:
        slot = models.TimetableSlot(
            course_id=course.id, section_id=section.id,
            day_of_week=tgt_date.weekday(), start_time=start_t, end_time=dtime(10,0),
            room="R101", grp=group
        )
        db.add(slot); db.flush()

    exists = (db.query(models.AttendanceSession)
                .filter_by(course_id=course.id, section_id=section.id, slot_id=slot.id, date=tgt_date)
                .first())
    if exists:
        return {"session_id": exists.id, "created": False}

    sess = models.AttendanceSession(
        course_id=course.id, section_id=section.id, slot_id=slot.id,
        date=tgt_date, grp=group, created_by="system"
    )
    db.add(sess); db.commit()
    return {"session_id": sess.id, "created": True}
