# backend/app/schemas.py
from pydantic import BaseModel
from datetime import date, time

class SectionOut(BaseModel):
    id: int
    name: str
    dept: str
    class Config:
        from_attributes = True

class SessionOut(BaseModel):
    id: int
    course_id: int
    section_id: int
    slot_id: int
    date: date
    grp: str
    class Config:
        from_attributes = True
        
class StudentOut(BaseModel):
    id: int
    roll_no: str
    name: str
    class Config:
        from_attributes = True

class StudentCourseSummary(BaseModel):
    course_id: int
    course_code: str
    course_name: str
    present: int
    absent: int
    od: int
    attendance_pct: float  # P / (P + A) * 100

class StudentSummary(BaseModel):
    student_id: int
    roll_no: str
    name: str
    from_date: date
    to_date: date
    totals: dict  # {"present": int, "absent": int, "od": int, "attendance_pct": float}
    by_course: list[StudentCourseSummary]

class DefaulterItem(BaseModel):
    student_id: int
    roll_no: str
    name: str
    present: int
    absent: int
    od: int
    attendance_pct: float  # P / (P + A) * 100
    
class CourseAgg(BaseModel):
    course_id: int
    course_code: str
    course_name: str
    present: int
    absent: int
    od: int
    attendance_pct: float  # P/(P+A) * 100

class DeptAgg(BaseModel):
    dept: str
    present: int
    absent: int
    od: int
    attendance_pct: float

class TotalsAgg(BaseModel):
    present: int
    absent: int
    od: int
    attendance_pct: float