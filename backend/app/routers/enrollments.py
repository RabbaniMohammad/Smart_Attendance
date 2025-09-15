# backend/app/routers/enrollments.py
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session
import csv, io

from app.db import get_db
from app import models
from app.auth import require_role
router = APIRouter(prefix="/enrollments", tags=["enrollments"], dependencies=[Depends(require_role(["incharge","hod"]))])
# router = APIRouter(prefix="/enrollments", tags=["enrollments"])

@router.post("/import")
async def import_enrollments(csv_file: UploadFile = File(...), db: Session = Depends(get_db)):
    """
    CSV headers (required):
    roll_no,course_code,section_name,group

    Behavior (MVP, pragmatic):
      - Upserts Students by roll_no (name defaults to roll_no if new).
      - Requires Course (by course_code); creates it if missing (name=code).
      - Upserts Section by section_name (dept left empty if unknown).
      - Upserts Enrollment (student_id, course_id, section_id, grp).
    """
    if not csv_file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Please upload a .csv file")

    raw = await csv_file.read()
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8")))

    need = {"roll_no","course_code","section_name","group"}
    if set(reader.fieldnames or []) != need and not need.issubset(set(reader.fieldnames or [])):
        raise HTTPException(status_code=400, detail=f"CSV must contain headers: {', '.join(sorted(need))}")

    created_students = 0
    created_sections = 0
    created_courses = 0
    created_enrollments = 0
    skipped = 0

    for row in reader:
        roll = (row.get("roll_no") or "").strip()
        code = (row.get("course_code") or "").strip()
        sname = (row.get("section_name") or "").strip()
        grp = ((row.get("group") or "A").strip() or "A").upper()
        if not (roll and code and sname and grp):
            skipped += 1
            continue

        # student
        student = db.query(models.Student).filter_by(roll_no=roll).first()
        if not student:
            student = models.Student(roll_no=roll, name=roll, section_id=None)  # section_id set by enrollment section
            db.add(student); db.flush()
            created_students += 1

        # course
        course = db.query(models.Course).filter_by(code=code).first()
        if not course:
            course = models.Course(code=code, name=code, dept="", has_lab=1 if code.endswith("L") else 0)
            db.add(course); db.flush()
            created_courses += 1

        # section
        section = db.query(models.Section).filter_by(name=sname).first()
        if not section:
            section = models.Section(name=sname, dept="")
            db.add(section); db.flush()
            created_sections += 1

        # if student's section was None, align them to this section
        if getattr(student, "section_id", None) in (None, 0):
            student.section_id = section.id

        # enrollment
        exists = (db.query(models.Enrollment)
                    .filter_by(student_id=student.id, course_id=course.id, section_id=section.id, grp=grp)
                    .first())
        if not exists:
            db.add(models.Enrollment(student_id=student.id, course_id=course.id, section_id=section.id, grp=grp))
            created_enrollments += 1

    db.commit()
    return {
        "created": {
            "students": created_students,
            "sections": created_sections,
            "courses": created_courses,
            "enrollments": created_enrollments,
        },
        "skipped_rows": skipped,
    }
