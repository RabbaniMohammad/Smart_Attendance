# backend/app/routers/auth.py
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, constr
from sqlalchemy.orm import Session

from app.db import get_db
from app import models
from app.auth import hash_password, verify_password, create_access_token

router = APIRouter(prefix="/auth", tags=["auth"])

class LoginRequest(BaseModel):
    username: str
    password: str

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    
class SignupRequest(BaseModel):
    username: constr(strip_whitespace=True, min_length=2)
    password: constr(min_length=6)
    full_name: str | None = None
    role: str  # "student" or "faculty"
    student_roll_no: str | None = None  # for students: link to existing roll or create

@router.post("/signup")
def signup(body: SignupRequest, db: Session = Depends(get_db)):
    role = body.role.lower()
    if role not in ("student", "faculty"):
        raise HTTPException(status_code=400, detail="Only student or faculty signup is allowed")
    if role == "student" and not body.student_roll_no:
        raise HTTPException(status_code=400, detail="student_roll_no is required for student signup")

    # Block duplicate usernames
    if db.query(models.User).filter(models.User.username == body.username).first():
        raise HTTPException(status_code=400, detail="Username already exists")

    # Create user
    user = models.User(
        username=body.username.strip(),
        full_name=(body.full_name or body.username).strip(),
        role=models.UserRole.student if role == "student" else models.UserRole.faculty,
        password_hash=hash_password(body.password),
    )
    db.add(user)
    db.flush()  # get user id

    if role == "student":
        roll = body.student_roll_no.strip()

        # Reuse existing student row if roll already present
        st = db.query(models.Student).filter(models.Student.roll_no == roll).first()
        if not st:
            # attach to an existing section (first one), or create UNASSIGNED
            sec = db.query(models.Section).order_by(models.Section.id.asc()).first()
            if not sec:
                sec = models.Section(name="UNASSIGNED", dept="NA")
                db.add(sec)
                db.flush()

            st = models.Student(
                roll_no=roll,
                name=body.full_name or roll,  # also lets /students/me/summary find by name==username if needed
                section_id=sec.id,            # <-- IMPORTANT: never None (NOT NULL column)
            )
            db.add(st)

    db.commit()

    token = create_access_token({"sub": user.username, "role": user.role.value})
    return {"access_token": token, "token_type": "bearer", "role": user.role.value}


@router.post("/login", response_model=TokenOut)
def login(body: LoginRequest, db: Session = Depends(get_db)):
    u = db.query(models.User).filter(models.User.username == body.username).first()
    if not u or not verify_password(body.password, u.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_access_token({"sub": u.username, "role": u.role.value})
    return TokenOut(access_token=token, role=u.role.value)

@router.post("/seed_demo_users")
def seed_demo_users(db: Session = Depends(get_db)):
    """Create/UPDATE demo users; passwords are reset to 'pass123'."""
    def upsert(username: str, role: str, full_name: str):
        u = db.query(models.User).filter(models.User.username == username).first()
        if not u:
            u = models.User(username=username, full_name=full_name,
                            role=models.UserRole(role), password_hash=hash_password("pass123"))
            db.add(u)
        else:
            u.role = models.UserRole(role)
            u.full_name = full_name
            u.password_hash = hash_password("pass123")  # force reset
    upsert("faculty1",   "faculty",   "Faculty One")
    upsert("incharge1",  "incharge",  "Incharge One")
    upsert("hod1",       "hod",       "Head of Dept")
    upsert("principal1", "principal", "Principal User")
    upsert("student1",   "student",   "Student One")
    db.commit()
    return {"ok": True}

# --- Dev helpers (safe to keep in hackathon; remove in prod) ---

class UserLite(BaseModel):
    username: str
    role: str
    class Config:
        from_attributes = True

@router.get("/debug_users", response_model=list[UserLite])
def debug_users(db: Session = Depends(get_db)):
    return [UserLite(username=u.username, role=u.role.value)
            for u in db.query(models.User).order_by(models.User.username).all()]

@router.post("/dev_set_password")
def dev_set_password(username: str = Query(...), password: str = Query(...), db: Session = Depends(get_db)):
    u = db.query(models.User).filter(models.User.username == username).first()
    if not u:
        raise HTTPException(status_code=404, detail="User not found")
    u.password_hash = hash_password(password)
    db.commit()
    return {"ok": True}
