
import asyncio
from crawl4ai import *
import os

import json
import google.generativeai as genai
from google.generativeai import types
from dotenv import load_dotenv

load_dotenv()

BASE_FOLDER = "linkedin_profiles"
from urllib.parse import urlparse

def extract_username(url: str) -> str:
    if not url:
        return ""

    # Normalize and parse
    parsed = urlparse(url.strip())
    path = parsed.path  

    username = path.replace("/in/", "").strip("/")
    return username

async def crawl_linkedin(url: str):
   
    username = extract_username(url)
    print("username:", username)
    
    # Create linkedin_profiles folder if it doesn't exist
    os.makedirs(BASE_FOLDER, exist_ok=True)
    
    # Create markdown file: linkedin_profiles/satya-nadella.md
    output_file = os.path.join(BASE_FOLDER, f"{username}.md")
    
    # Skip if file already exists
    if os.path.exists(output_file):
        return f"{username}.md"
    
    async with AsyncWebCrawler() as crawler:
        result = await crawler.arun(url=url)
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(result.markdown)

    print("crawled and saved:", output_file)
    return f"{username}.md"




GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY is not set in environment variables!")

# Initialize Gemini client
client = genai.configure(api_key=GEMINI_API_KEY)

def extract_linkedin_profile_data(profile_text: str) -> dict:
    """
    Extracts structured LinkedIn profile information (name, education, experience, skills, etc.)
    from raw web-scraped text using Google Gemini API.

    Args:
        profile_text (str): The raw text content scraped from a LinkedIn profile.
        file_name (str): Optional filename or profile identifier for context.

    Returns:
        dict: Structured JSON containing extracted candidate information.
    """

    prompt = f"""
Analyze the following LinkedIn web-scraped profile data and extract structured candidate information.

LinkedIn Profile text data:
{profile_text}

Please extract and infer as much structured information as possible from the given profile text.

Return the response strictly in the following JSON format:

{{
    "full_name": "Extract the candidate's full name from the profile. Use the most complete version.",
    "location": "Extract the current location or city mentioned. If not found, use null.",
    "education": [
        {{
            "degree": "Extract the exact degree name (e.g., 'B.Tech in Computer Science').",
            "institution": "Extract the college/university name.",
            "start_year": "Extract or infer if mentioned.",
            "end_year": "Extract or infer if mentioned."
        }}
    ],
    "experience": [
        {{
            "title": "Extract job title (e.g., 'Software Engineer').",
            "company": "Extract organization name.",
            "start_date": "Extract or infer start date (month/year if available).",
            "end_date": "Extract or infer end date, or 'Present' if current role.",
            "duration": "If start and end dates are available, calculate duration in years/months. otherwise return empty string.",
        }}
    ],
    
    "skills": "All distinct skills explicitly mentioned or implied (e.g., 'Python', 'Machine Learning'). Return as a list of strings.",
    
    "email": "Extract any email address mentioned. If none, output null.",
    "certifications": [
        {{
            "name": "Extract the certification title.",
            "issuer": "Extract issuing organization if available.",
            "year": "Extract year obtained if mentioned."
        }}
    ],
    "projects": [
        {{
            "title": "Extract project name.",
            "description": "Short summary of what the project involved or achieved."
        }}
    ]
}}

Extraction and Formatting Rules:
- Return only valid JSON. No markdown, explanations, or commentary.
- Do not hallucinate values — if unavailable, return null or [].
- Use best judgment to infer structured fields even if unformatted.
- Calculate total experience accurately by summing durations from experience field.
- Merge duplicates intelligently.
"""

    model = genai.GenerativeModel(
        model_name="gemini-2.5-pro",
        generation_config=types.GenerationConfig(
            temperature=0.3,
            response_mime_type="application/json"
        )
    )
    response = model.generate_content(contents=prompt)
    try:
        response=json.loads(response.text)
        print(response)
    except Exception as e:
        print("Error parsing model response:", e)
        print("Raw response:", response.text)

    experience=response.get("experience")
    sum_of_duration=0.0
    for exp in experience:
        duration=exp.get("duration")
        print(calculate_duration(duration),"duration")
        sum_of_duration+=calculate_duration(duration)
        sum_of_duration=round(sum_of_duration,2)

    # response["total_experience"]=sum_of_durations
    # print(sum_of_duration,"sum of duration")
    

  

    # total_duration=calculate_duration(total_duration)
    skills=response.get("skills")
    return sum_of_duration,skills

def calculate_duration(duration:str)->float:
    if not duration:
        return 0.0
    years = 0
    months = 0
    parts = duration.split()
    for i in range(0, len(parts), 2):
        if parts[i+1].startswith("year"):
            years += int(parts[i])
        elif parts[i+1].startswith("month"):
            months += int(parts[i])
    total_years = years + months / 12
    return round(total_years, 2)


# if __name__ == "__main__":
#     # Example: loading one web-scraped profile
#     url = "https://linkedin.com/in/ankit-anand-13b334213"
#     file_name = asyncio.run(crawl_linkedin(url))
#     print("Fetched data:", file_name)

#     # Construct full path to the specific file
#     file_path = os.path.join(BASE_FOLDER, file_name)

#     # Check if the file exists
#     if os.path.isfile(file_path):
#         # Read profile content
#         with open(file_path, "r", encoding="utf-8") as f:
#             profile_data = f.read()

#         # Extract structured data
#         result = extract_linkedin_profile_data(profile_data)
#         print(f"Result for {file_name}:")
#         print(result)
#         print("-" * 50)
#     else:
#         print(f"File not found: {file_path}")
