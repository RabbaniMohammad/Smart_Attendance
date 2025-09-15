# backend/app/models.py
from datetime import date, time
from sqlalchemy import Enum as SAEnum
import enum
from sqlalchemy import (
    String, Integer, Date, Time, DateTime, Text, ForeignKey,
    UniqueConstraint,Index, func, Enum as SAEnum
)
from sqlalchemy.orm import Mapped, mapped_column
from app.db import Base

# Keep names short & unique for MVP

class Section(Base):
    __tablename__ = "sections"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    dept: Mapped[str] = mapped_column(String(50), default="")

class Course(Base):
    __tablename__ = "courses"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(100))
    dept: Mapped[str] = mapped_column(String(50), default="")
    has_lab: Mapped[int] = mapped_column(Integer, default=0)  # 0/1

class Student(Base):
    __tablename__ = "students"
    id: Mapped[int] = mapped_column(primary_key=True)
    roll_no: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(100))
    section_id: Mapped[int] = mapped_column(ForeignKey("sections.id"))

class Enrollment(Base):
    __tablename__ = "enrollments"
    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"))
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id"))
    section_id: Mapped[int] = mapped_column(ForeignKey("sections.id"))
    grp: Mapped[str] = mapped_column(String(2), default="A")  # A/B (split labs)
    __table_args__ = (
        UniqueConstraint("student_id", "course_id", "grp", name="uq_enroll_student_course_grp"),
    )

class TimetableSlot(Base):
    __tablename__ = "timetable_slots"
    id: Mapped[int] = mapped_column(primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id"))
    section_id: Mapped[int] = mapped_column(ForeignKey("sections.id"))
    day_of_week: Mapped[int] = mapped_column(Integer)  # 0=Mon ... 6=Sun
    start_time: Mapped[time] = mapped_column(Time)
    end_time: Mapped[time] = mapped_column(Time)
    room: Mapped[str] = mapped_column(String(30), default="")
    grp: Mapped[str] = mapped_column(String(2), default="A")
    __table_args__ = (
        UniqueConstraint("course_id", "section_id", "day_of_week", "start_time", "grp",
                         name="uq_slot_course_section_dow_time_grp"),
    )

class AttendanceSession(Base):
    __tablename__ = "attendance_sessions"
    id: Mapped[int] = mapped_column(primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id"))
    section_id: Mapped[int] = mapped_column(ForeignKey("sections.id"))
    slot_id: Mapped[int] = mapped_column(ForeignKey("timetable_slots.id"))
    date: Mapped[date] = mapped_column(Date, index=True)
    grp: Mapped[str] = mapped_column(String(2), default="A")
    created_by: Mapped[str] = mapped_column(String(50), default="system")
    __table_args__ = (
        UniqueConstraint("course_id", "section_id", "slot_id", "date", name="uq_session_unique"),
    )

class AttendanceMark(Base):
    __tablename__ = "attendance_marks"
    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("attendance_sessions.id"), index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"))
    status: Mapped[str] = mapped_column(String(2), default="P")  # P/A/OD
    marked_by: Mapped[str] = mapped_column(String(50), default="faculty")
    marked_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())
    note: Mapped[str | None] = mapped_column(Text)
    __table_args__ = (
        UniqueConstraint("session_id", "student_id", name="uix_mark_session_student"),
        Index("ix_marks_session", "session_id"),
    )

class Holiday(Base):
    __tablename__ = "holidays"
    id: Mapped[int] = mapped_column(primary_key=True)
    date: Mapped[date] = mapped_column(Date, unique=True)
    reason: Mapped[str] = mapped_column(String(100), default="")

class UserRole(enum.Enum):
    student = "student"
    faculty = "faculty"
    incharge = "incharge"
    hod = "hod"
    principal = "principal"

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    full_name: Mapped[str | None] = mapped_column(String(120))
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[UserRole] = mapped_column(SAEnum(UserRole), index=True)
    

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("attendance_sessions.id"), index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"))
    old_status: Mapped[str | None] = mapped_column(String(2), nullable=True)  # None = created
    new_status: Mapped[str] = mapped_column(String(2))                        # P/A/OD
    marked_by: Mapped[str] = mapped_column(String(50), default="faculty")
    marked_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())
    note: Mapped[str | None] = mapped_column(Text)
