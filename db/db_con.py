import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, Column, Integer, String, Float,Text,ForeignKey
from sqlalchemy.orm import declarative_base,relationship
from sqlalchemy.dialects.postgresql import UUID
import uuid
load_dotenv()

DB_USER = os.getenv("DB_USER")
DB_PASS = os.getenv("DB_PASS")
DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_NAME = os.getenv("DB_NAME")

# SQLAlchemy engine
engine = create_engine(f"postgresql+psycopg2://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}")


Base = declarative_base()


class Recruiter(Base):
    __tablename__ = "recruiters"

    # id = Column(UUID(as_uuid=True), primary_key=True, index=True, default=uuid.uuid4)
    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True)
    password = Column(String, nullable=False) 

    applicants = relationship("Applicants", back_populates="recruiter")


class Applicants(Base):
    __tablename__ = "applicants"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String, nullable=False)
    phone_number = Column(String)
    email = Column(String, index=True)  # removed unique=True
    linkedin_url = Column(String, index=True)  # removed unique=True
    education = Column(String)
    experience_years = Column(Float)
    skills = Column(Text)
    source = Column(String)
    resume_link = Column(String)

    recruiter_id = Column(Integer, ForeignKey("recruiters.id")) 
    recruiter = relationship("Recruiter", back_populates="applicants")


class Candidate(Base):
    __tablename__ = "candidates"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String, nullable=False)      
    phone_number = Column(String)                           
    email = Column(String, unique=True, index=True)  
    linkedin_url = Column(String, unique=True, index=True) 
    education = Column(String)
    experience_years = Column(Float)
    skills = Column(Text)
    source = Column(String)
    resume_link = Column(String)
    


