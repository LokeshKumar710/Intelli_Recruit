
from typing import List, Optional
import os
import json
import google.generativeai as genai
import PyPDF2
from dotenv import load_dotenv
load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
genai.configure(api_key=GEMINI_API_KEY)


def get_folder_state(folder_path: str) -> dict:
    """
    Returns a dict mapping file names to their last modified time.
    """
    state = {}
    for root, dirs, files in os.walk(folder_path):
        for name in files:
            file_path = os.path.join(root, name)
            state[file_path] = os.path.getmtime(file_path)
    return state

file = "resume_analysis_results/folder_state.json"

def has_folder_changed(folder_path: str) -> bool:
    current_state = get_folder_state(folder_path)
    if os.path.exists(file):
        with open(file, "r") as f:
            prev_state = json.load(f)
        if prev_state == current_state:
            return False
    # Save the new state
    os.makedirs(os.path.dirname(file), exist_ok=True)
    with open(file, "w") as f:
        json.dump(current_state, f)
    return True

def extract_text_from_pdf(pdf_path: str) -> str:
    
    try:
        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text()
            return text
    except Exception as e:
        print(f"Error reading PDF {pdf_path}: {str(e)}")
        return ""


def get_resume_files_from_folder(folder_path: str) -> List[str]:
    """Get all PDF files from folder"""
    resume_files = []
    
    if os.path.isdir(folder_path):
        for file in os.listdir(folder_path):
            if file.lower().endswith('.pdf'):
                resume_files.append(os.path.join(folder_path, file))
    
    return resume_files


def analyze_resume_with_gemini(resume_text: str, domain: Optional[str] = None) -> dict:
    """Analyze resume using Gemini AI, including spelling and ATS-friendliness checks."""

    domain_context = f"with focus on {domain} domain" if domain else ""

    prompt = f"""
    You are an expert resume analyzer and ATS evaluator.

    Analyze the following resume {domain_context} and return structured information in strict JSON format.

    Extract the following fields:
    1. Full Name
    2. Email address
    3. Phone number
    4. Education (degree, institution, year, field of study)
    5. Total years of experience: take into account all relevant work experience
    6. Domain-specific experience (if {domain} is mentioned)
    7. Skills (technical and soft)
    8. Projects (name, description, technologies used, impact/results)
    9. ATS-friendly highlights (5–10 quantifiable achievements starting with strong action verbs)
    10. LinkedIn URL (if present)
    11. Match Score (0–100)
    12. Spelling mistakes — list all misspelled or suspicious words from the resume
    13. ATS-friendliness — analyze if the resume is compatible with Applicant Tracking Systems (ATS)
        and return:
        {{
            "is_ats_friendly": true/false,
            "ats_score": (0–100),
            "ats_feedback": "specific feedback for improvement"
        }}

    The final response must be ONLY valid JSON in this exact format:
    {{
        "name": "Full Name",
        "email": "email@example.com",
        "phone": "+1234567890",
        "education": [
            {{
                "degree": "Bachelor of Technology",
                "institution": "University Name",
                "year": "2020",
                "field": "Computer Science"
            }}
        ],
        "total_experience_years": 3.5,
        "domain_experience": "2 years in Machine Learning",
        "skills": ["Python", "TensorFlow", "AWS"],
        "projects": [
            {{
                "name": "Project Name",
                "description": "Brief description",
                "technologies": ["Python", "React"],
                "impact": "Increased efficiency by 40%"
            }}
        ],
        "ats_highlights": [
            "Engineered scalable microservices architecture serving 1M+ users",
            "Designed ML pipeline reducing processing time by 60%"
        ],
        "linkedin_url": "https://linkedin.com/in/username",
        "match_score": 85,
        "spelling_errors": ["manger", "Deveoper"],
        "ats_analysis": {{
            "is_ats_friendly": true,
            "ats_score": 92,
            "ats_feedback": "Well-structured with clear sections and proper keyword density."
        }}
    }}

    Resume Content:
    {resume_text}
    """

    try:
        # Call Gemini API
        model = genai.GenerativeModel('gemini-2.5-pro')
        response = model.generate_content(prompt)

        response_text = response.text.strip()

        # Clean markdown formatting if present
        if response_text.startswith("```json"):
            response_text = response_text[7:]
        if response_text.startswith("```"):
            response_text = response_text[3:]
        if response_text.endswith("```"):
            response_text = response_text[:-3]

        response_text = response_text.strip()

        # Parse response JSON
        candidate_data = json.loads(response_text)
        return candidate_data

    except json.JSONDecodeError as e:
        print(f"JSON parsing error: {e}")
        print(f"Response text: {response_text}")
        return {"error": "Invalid JSON from Gemini", "details": str(e)}

    except Exception as e:
        print(f"Error analyzing resume with Gemini: {e}")
        return {"error": "Gemini analysis failed", "details": str(e)}


# print(get_resume_files_from_folder("/home/lokesh/Documents/backend_4_end/backend/resume"))

# for i in get_resume_files_from_folder("/home/lokesh/Documents/backend_4_end/backend/resume"):
#     # print(extract_text_from_pdf(i)[:100])
#         print(analyze_resume_with_gemini(extract_text_from_pdf(i), domain="Machine Learning"))

