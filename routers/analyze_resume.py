from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import Optional
import os
import json
import google.generativeai as genai
from routers.upload import get_db, get_recruiter_id, verify_recruiter
from utils.resume import *
from pathlib import Path
import time
import concurrent.futures
router = APIRouter()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
genai.configure(api_key=GEMINI_API_KEY)

folder_path="/home/lokesh/Documents/backend_4_end/backend/resume"


@router.post("/analyze-resumes")
async def analyze_resumes(
    domain: Optional[str] = None,
    db: Session = Depends(get_db),
    recruiter_id: int = Depends(get_recruiter_id)
):
    try:
        verify_recruiter(recruiter_id, db)
        if not os.path.isdir(folder_path):
            raise HTTPException(status_code=400, detail="Invalid folder path provided.")
        
        if not has_folder_changed(folder_path):
            return {
                "status": "skipped",
                "message": "No changes detected in resume folder. Analysis not run."
            }
        
        resume_files = get_resume_files_from_folder(folder_path)
        if not resume_files:
            raise HTTPException(status_code=404, detail=f"No PDF files found in {folder_path}")
        
        print(f"Found {len(resume_files)} resume files")
        
        output_dir = Path("resume_analysis_results")
        output_dir.mkdir(exist_ok=True)
        output_path = output_dir / f"resume_analysis_{recruiter_id}.json"
        
        analyzed_candidates = []
        errors = []
        
        def process_resume(resume_path):
            file_name = os.path.basename(resume_path)
            try:
                resume_text = extract_text_from_pdf(resume_path)
                if not resume_text or len(resume_text.strip()) < 100:
                    return (None, {"file": file_name, "error": "Insufficient text extracted from PDF"})
                
                candidate_data = analyze_resume_with_gemini(resume_text, domain)
                if candidate_data:
                    candidate_data["resume_file"] = file_name
                    return (candidate_data, None)
                else:
                    return (None, {"file": file_name, "error": "Failed to analyze resume with Gemini"})
            except Exception as e:
                return (None, {"file": file_name, "error": str(e)})
        print("start time:", time.strftime("%H:%M:%S", time.localtime()))
        # Use ThreadPoolExecutor with 5 workers for multithreading
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
  
            futures = [executor.submit(process_resume, resume_path) for resume_path in resume_files]
            
            # Wait for all tasks to complete and collect results
            for future in concurrent.futures.as_completed(futures):
                candidate_data, error = future.result()
                if candidate_data:
                    spelling_mistakes = candidate_data.get("spelling_mistakes", [])
                    ats_check= candidate_data.get("ats_analysis").get("is_ats_friendly")
                    print(f"ATS Check for {candidate_data.get('resume_file')}: {ats_check}")
                    print(f"Spelling mistakes for {candidate_data.get('resume_file')}: {spelling_mistakes}")
                    if len(spelling_mistakes) == 0 and ats_check:
                        analyzed_candidates.append(candidate_data)
                    else:
                        print(f"Skipping candidate {candidate_data.get('resume_file')}")
            if error:
                errors.append(error)

        print("end time:", time.strftime("%H:%M:%S", time.localtime()))
        
        
  
        analyzed_candidates.sort(key=lambda x: x.get("match_score", 0), reverse=True)
      
        result_data = {
            "status": "success",
            "recruiter_id": recruiter_id,
            "total_resumes_found": len(resume_files),
            "analyzed": len(analyzed_candidates),
            "domain_focus": domain or "General",
            "candidates": analyzed_candidates,
            "errors": errors if errors else None,
            "message": f"Successfully analyzed {len(analyzed_candidates)} resumes."
        }
        output_data = {
            "status": "success",
            "recruiter_id": recruiter_id,
            "total_resumes_found": len(resume_files),
            "analyzed": len(analyzed_candidates),

        }
        
        # Save results
        with open(output_path, "w", encoding="utf-8") as json_file:
            json.dump(result_data, json_file, indent=4)
        
        print(f"Results saved to {output_path.resolve()}")
        return output_data
    except Exception as e:
        print(f"Critical error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/get-analyzed-candidates/{recruiter_id}")
async def get_analyzed_candidates(
    recruiter_id: int,
    top_k: int,
    db: Session = Depends(get_db)
):
    try:
        verify_recruiter(recruiter_id, db)
        file_path = Path("resume_analysis_results") / f"resume_analysis_{recruiter_id}.json"

        if not file_path.exists():
            return {
                "status": "success",
                "message": f"No analyzed candidates found for recruiter_id={recruiter_id}",
                "candidates": []
            }
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        candidates = data.get("candidates", [])
        if not candidates:
            return {
                "status": "success",
                "message": "No analyzed candidates found",
                "candidates": []
            }
        sorted_candidates = sorted(
            candidates,
            key=lambda x: x.get("match_score", 0),
            reverse=True
        )[:top_k]
        return {
            "status": "success",
            "recruiter_id": recruiter_id,
            "total_candidates": len(sorted_candidates),
            "candidates": sorted_candidates
        }
    except Exception as e:
        print(f"Error reading JSON for recruiter {recruiter_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
