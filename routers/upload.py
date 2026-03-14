from fastapi import APIRouter, UploadFile, File, HTTPException, Depends,Header
from sqlalchemy.orm import Session
import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker
from db.db_con import engine, Base,Candidate,Recruiter,Applicants
from utils.helper import extract_username, extract_linkedin_profile_data
import os
from typing import List,Optional
from pydantic import BaseModel
router = APIRouter()


BASE_FOLDER = "linkedin_profiles"
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class MatchRequest(BaseModel):
    required_skills: List[str]
    min_experience: int
    max_experience: Optional[int] = None  

def get_recruiter_id(recruiter_id: int = Header(..., alias="Recruiter-ID")) -> int:
    """Extract and validate recruiter ID from header"""
    return recruiter_id

def verify_recruiter(recruiter_id: int, db: Session):
    """Verify that recruiter exists"""
    recruiter = db.query(Recruiter).filter(Recruiter.id == recruiter_id).first()
    if not recruiter:
        raise HTTPException(status_code=404, detail="Recruiter not found")
    return recruiter              
        

@router.post("/upload-excel/")
async def upload_excel(
    file: UploadFile = File(...), 
    db: Session = Depends(get_db),
    recruiter_id: int = Depends(get_recruiter_id)
):
    # Verify recruiter exists
    verify_recruiter(recruiter_id, db)
    
    if not file.filename.endswith((".xls", ".xlsx")):
        raise HTTPException(status_code=400, detail="Invalid file type. Upload an Excel file.")

    try:
        df = pd.read_excel(file.file)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error reading Excel file: {e}")

    if "LinkedInURL" not in df.columns:
        raise HTTPException(status_code=400, detail="Missing required column: linkedin_url")

    inserted = 0
    skipped = 0

    # Fetch existing linkedin URLs and emails for THIS recruiter only
    existing_linkedin = set(
        row[0] for row in db.query(Applicants.linkedin_url)
        .filter(
            Applicants.linkedin_url.isnot(None),
            Applicants.recruiter_id == recruiter_id
        ).all()
    )
    existing_emails = set(
        row[0] for row in db.query(Applicants.email)
        .filter(
            Applicants.email.isnot(None),
            Applicants.recruiter_id == recruiter_id
        ).all()
    )

    for _, row in df.iterrows():
        linkedin_url = row.get("LinkedInURL")
        email = row.get("Email")

        if pd.isna(linkedin_url) or pd.isna(email):
            skipped += 1
            continue

        if linkedin_url in existing_linkedin or email in existing_emails:
            skipped += 1
            continue

        applicant = Applicants(
            full_name=row.get("FullName"),
            phone_number=row.get("ContactNumber"),
            email=email,
            linkedin_url=linkedin_url,
            education=row.get("Education"),
            experience_years=row.get("ExperienceYears"),
            skills=row.get("Skills"),
            source=row.get("Source"),
            resume_link=row.get("ResumeLink"),
            recruiter_id=recruiter_id  # Associate with recruiter
        )

        db.add(applicant)
        inserted += 1
        existing_linkedin.add(linkedin_url)
        existing_emails.add(email)

    db.commit()

    return {"inserted": inserted, "skipped": skipped}


@router.get("/get-all-candidates/")
async def get_candidates(
    db: Session = Depends(get_db),
    recruiter_id: int = Depends(get_recruiter_id)
):
    # Verify recruiter exists
    verify_recruiter(recruiter_id, db)
    
    # Get all candidates for this recruiter
    candidates = db.query(Applicants).filter(
        Applicants.recruiter_id == recruiter_id
    ).all()
    
    result = [
        {"name": c.full_name, "email": c.email}
        for c in candidates
    ]
    
    return {"candidates": result}



@router.get("/candidates/{candidate_id}")
async def get_candidate(
    candidate_id: int, 
    db: Session = Depends(get_db),
    recruiter_id: int = Depends(get_recruiter_id)
):
    # Verify recruiter exists
    verify_recruiter(recruiter_id, db)
    
    # Get candidate only if they belong to this recruiter
    candidate = db.query(Applicants).filter(
        Applicants.id == candidate_id,
        Applicants.recruiter_id == recruiter_id
    ).first()
    
    if candidate is None:
        raise HTTPException(
            status_code=404, 
            detail="Candidate not found or does not belong to this recruiter"
        )
    return candidate


@router.put("/update_candidates_from_saved_profiles")
def update_candidates_from_saved_profiles(
    db: Session = Depends(get_db),
    recruiter_id: int = Depends(get_recruiter_id)
):
    try:
        # Verify recruiter exists
        verify_recruiter(recruiter_id, db)
        
        # Get only candidates for this recruiter
        candidates = db.query(Applicants).filter(
            Applicants.recruiter_id == recruiter_id
        ).all()

        if not candidates:
            raise HTTPException(
                status_code=404, 
                detail="No candidates found for this recruiter."
            )

        updated_count = 0
        skipped = []
        errors = []

        for candidate in candidates:
            try:
                linkedin_url = candidate.linkedin_url
                print(f"\nProcessing: {linkedin_url}")

                if not linkedin_url:
                    skipped.append({"name": candidate.full_name, "reason": "No LinkedIn URL"})
                    continue

                file_name = extract_username(linkedin_url) + ".md"
                print(f"Derived filename: {file_name}")

                file_path = os.path.join(BASE_FOLDER, file_name)
                print(f"Checking file: {file_path}")

                if not os.path.isfile(file_path):
                    skipped.append({"name": candidate.full_name, "reason": f"File not found: {file_path}"})
                    continue

                with open(file_path, "r", encoding="utf-8") as f:
                    profile_data = f.read()

                total_experience, skills = extract_linkedin_profile_data(profile_data)
                print(f"Extracted: {total_experience} years, {skills}")

                if isinstance(skills, list):
                    skills_str = ", ".join(str(s).strip() for s in skills)
                else:
                    skills_str = str(skills).strip()

                candidate.skills = skills_str
                candidate.experience_years = total_experience

                db.add(candidate)
                updated_count += 1
                print(f"Updated {candidate.full_name} → {total_experience} years, skills: {skills_str}")

            except Exception as e:
                error_msg = f"Error processing {candidate.full_name}: {str(e)}"
                print(f" {error_msg}")
                errors.append(error_msg)
                continue

        db.commit()
        print(f"\n Database commit successful: {updated_count} candidates updated")

        return {
            "status": "success",
            "updated_count": updated_count,
            "skipped": skipped,
            "errors": errors,
            "message": f"Profiles updated: {updated_count}, skipped: {len(skipped)}, errors: {len(errors)}"
        }

    except Exception as e:
        print(f" Critical error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/match-candidates")
def match_candidates(
    request: MatchRequest,
    db: Session = Depends(get_db),
    recruiter_id: int = Depends(get_recruiter_id)
) -> dict:
    try:
        # Verify recruiter exists
        verify_recruiter(recruiter_id, db)
        
        required_skills_lower = [skill.strip().lower() for skill in request.required_skills]

        if not required_skills_lower:
            raise HTTPException(status_code=400, detail="At least one skill is required")

        if request.max_experience is not None and request.max_experience < request.min_experience:
            raise HTTPException(
                status_code=400,
                detail="Max experience cannot be less than min experience"
            )

        # Auto-detect filter type
        if request.max_experience is None:
            filter_type = "minimum"
        else:
            filter_type = "range"

        # Get only candidates for this recruiter
        candidates = db.query(Applicants).filter(
            Applicants.recruiter_id == recruiter_id
        ).all()

        if not candidates:
            raise HTTPException(
                status_code=404, 
                detail="No candidates found for this recruiter."
            )

        matched_candidates = []

        for candidate in candidates:
            candidate_exp = candidate.experience_years or 0.0
            if not candidate.skills:
                continue

            # Filter by experience based on filter_type
            experience_match = False

            if filter_type == "minimum":
                experience_match = candidate_exp >= request.min_experience
            elif filter_type == "range":
                experience_match = (
                    request.min_experience <= candidate_exp <= request.max_experience
                )

            if not experience_match:
                continue

            # Parse candidate skills
            candidate_skills = [
                skill.strip().lower()
                for skill in candidate.skills.split(",")
            ]

            # Calculate skill match percentage
            matching_skills = [
                skill for skill in required_skills_lower
                if skill in candidate_skills
            ]
            skills_match_percentage = (
                len(matching_skills) / len(required_skills_lower) * 100
            )

            # Calculate experience match percentage
            if filter_type == "range":
                experience_range = request.max_experience - request.min_experience
                if experience_range == 0:
                    exp_match_percentage = 100.0 if candidate_exp == request.min_experience else 0.0
                else:
                    ideal_exp = (request.min_experience + request.max_experience) / 2
                    distance_from_ideal = abs(candidate_exp - ideal_exp)
                    exp_match_percentage = max(0, 100 - (distance_from_ideal / (experience_range / 2) * 100))
            else:
                exp_match_percentage = 100.0

            # Calculate overall match score
            overall_match_score = (skills_match_percentage + exp_match_percentage) / 2

            matched_candidates.append({
                "id": candidate.id,
                "name": candidate.full_name,
                "email": candidate.email,
                "phone": candidate.phone_number,
                "overall_match_score": round(overall_match_score, 2),
                "skills_match_percentage": round(skills_match_percentage, 2),
                "experience_match_percentage": round(exp_match_percentage, 2)
            })

        # Sort by overall match score (highest first)
        matched_candidates.sort(key=lambda x: x["overall_match_score"], reverse=True)

        # Create filter description
        if filter_type == "minimum":
            exp_description = f">= {request.min_experience} years"
        else:
            exp_description = f"{request.min_experience} - {request.max_experience} years"

        return {
            "status": "success",
            "total_candidates_in_db": len(candidates),
            "matched_count": len(matched_candidates),
            "required_skills": request.required_skills,
            "experience_filter": {
                "type": filter_type,
                "min": request.min_experience,
                "max": request.max_experience,
                "description": exp_description
            },
            "candidates": matched_candidates
        }

    except Exception as e:
        print(f"Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))