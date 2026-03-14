from routers.upload import get_db
import bcrypt
from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy.orm import Session
from db.db_con import Recruiter,Applicants
from pydantic import BaseModel

router = APIRouter()

def hash_password(password: str):
    salt = bcrypt.gensalt()
    print(password.encode("utf-8"))
    hashed= bcrypt.hashpw(password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed: bytes):
    return bcrypt.checkpw(plain_password.encode("utf-8"), hashed.encode("utf-8"))


class LoginRequest(BaseModel):
    email: str
    password: str
    
class SignupRequest(BaseModel):
    full_name: str
    email: str
    password: str

@router.post("/signup")
def signup(request: SignupRequest, db: Session = Depends(get_db)):
    existing = db.query(Recruiter).filter(Recruiter.email == request.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered. Please log in.")

    hashed_password = hash_password(request.password)
    new_recruiter = Recruiter(
        full_name=request.full_name,
        email=request.email,
        password=hashed_password
    )
    db.add(new_recruiter)
    db.commit()
    db.refresh(new_recruiter)

    return {
        "status": "success",
        "message": "Signup successful",
        "recruiter_id": new_recruiter.id,
        "full_name": new_recruiter.full_name,
        "email": new_recruiter.email
    }


@router.post("/login")
def login(request: LoginRequest, db: Session = Depends(get_db)):
    recruiter = db.query(Recruiter).filter(Recruiter.email == request.email).first()
    if not recruiter:
        raise HTTPException(status_code=404, detail="Invalid email. Please sign up first.")

    if not verify_password(request.password, recruiter.password):
        raise HTTPException(status_code=401, detail="Invalid password")

    return {
        "status": "success",
        "message": "Login successful",
        "recruiter_id": recruiter.id,
        "full_name": recruiter.full_name,
        "email": recruiter.email
    }