# backend/app/routers/timetable.py
from datetime import date, datetime
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session
import csv, io

from app.db import get_db
from app import models
from app.auth import require_role
router = APIRouter(prefix="/timetable", tags=["timetable"], dependencies=[Depends(require_role(["incharge","hod"]))])

# router = APIRouter(prefix="/timetable", tags=["timetable"])

def _norm_dow(s: str) -> int:
    s = s.strip().lower()
    names = {"mon":0,"monday":0,"tue":1,"tuesday":1,"wed":2,"wednesday":2,
             "thu":3,"thursday":3,"fri":4,"friday":4,"sat":5,"saturday":5,"sun":6,"sunday":6}
    if s.isdigit():
        v = int(s)
        if 0 <= v <= 6: return v
    if s in names: return names[s]
    raise ValueError("Invalid day_of_week")

def _hmm_to_time(s: str):
    # Accept "09:00" or "9:00"
    try:
        return datetime.strptime(s.strip(), "%H:%M").time()
    except ValueError:
        return datetime.strptime(s.strip(), "%H:%M:%S").time()

@router.post("/import")
async def import_timetable(csv_file: UploadFile = File(...), db: Session = Depends(get_db)):
    """
    CSV columns (header required):
    course_code,course_name,section_name,dept,day_of_week,start_time,end_time,room,group
    day_of_week: 0-6 (0=Mon) or Mon/Tue/...
    start/end_time: HH:MM (24h)
    group: A or B (optional; default A)
    """
    if not csv_file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Please upload a .csv file")

    data = await csv_file.read()
    reader = csv.DictReader(io.StringIO(data.decode("utf-8")))

    created_courses = created_sections = created_slots = 0

    for row in reader:
        code = row["course_code"].strip()
        cname = row.get("course_name", code).strip()
        sname = row["section_name"].strip()
        dept = row.get("dept", "").strip()
        dow = _norm_dow(row["day_of_week"])
        start_t = _hmm_to_time(row["start_time"])
        end_t = _hmm_to_time(row["end_time"])
        room = row.get("room", "").strip()
        grp = (row.get("group") or "A").strip().upper()

        # Upsert course
        course = db.query(models.Course).filter_by(code=code).first()
        if not course:
            course = models.Course(code=code, name=cname, dept=dept)
            db.add(course); db.flush()
            created_courses += 1

        # Upsert section
        section = db.query(models.Section).filter_by(name=sname).first()
        if not section:
            section = models.Section(name=sname, dept=dept)
            db.add(section); db.flush()
            created_sections += 1

        # Upsert slot
        slot = (db.query(models.TimetableSlot)
                  .filter_by(course_id=course.id, section_id=section.id,
                             day_of_week=dow, start_time=start_t, grp=grp)
                  .first())
        if not slot:
            slot = models.TimetableSlot(course_id=course.id, section_id=section.id,
                                        day_of_week=dow, start_time=start_t, end_time=end_t,
                                        room=room, grp=grp)
            db.add(slot); db.flush()
            created_slots += 1

    db.commit()

    # Create today's sessions for matching weekday
    today = date.today()
    dow_today = today.weekday()  # 0=Mon
    todays_slots = db.query(models.TimetableSlot).filter_by(day_of_week=dow_today).all()

    created_sessions = 0
    for slot in todays_slots:
        exists = (db.query(models.AttendanceSession)
                    .filter_by(course_id=slot.course_id, section_id=slot.section_id,
                               slot_id=slot.id, date=today).first())
        if not exists:
            sess = models.AttendanceSession(
                course_id=slot.course_id, section_id=slot.section_id,
                slot_id=slot.id, date=today, grp=slot.grp, created_by="system"
            )
            db.add(sess); created_sessions += 1
    db.commit()

    return {
        "created": {
            "courses": created_courses,
            "sections": created_sections,
            "slots": created_slots,
            "today_sessions": created_sessions
        }
    }
