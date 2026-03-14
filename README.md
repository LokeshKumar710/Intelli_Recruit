# IntelliRecruit – AI Powered Recruitment Management System

IntelliRecruit is an AI-powered unified recruitment platform designed to simplify and automate the hiring process. It centralizes candidate information, verifies LinkedIn profiles, extracts insights from resumes, and ranks candidates using intelligent skill matching.

The platform helps recruiters, staffing agencies, and HR teams manage large volumes of candidates efficiently while reducing manual work and improving hiring accuracy.

---

## 🚀 Key Features

### Centralized Candidate Management
- Stores all candidate data in a single platform.
- Eliminates duplicate profiles automatically.
- Keeps candidate records accurate and up to date.

### LinkedIn Profile Verification
- Verifies candidate profile completeness.
- Validates profile photo, education, experience, and skills.
- Performs bulk profile analysis for multiple candidates.

### Resume Parsing & Verification
- Extracts structured data from resumes automatically.
- Identifies skills, experience, education, and certifications.
- Processes large numbers of resumes efficiently.

### AI-Based Candidate Ranking
- Matches candidates with recruiter job requirements.
- Ranks candidates based on skill alignment and experience.
- Helps recruiters shortlist top candidates quickly.

---

## 🏗 System Architecture

The platform follows a modern AI-powered architecture:

1. Candidate data is collected from multiple sources such as resumes, Excel files, and recruiter inputs.
2. The system removes duplicate candidate entries and stores the data in a centralized database.
3. LinkedIn profiles are verified to ensure authenticity and enrich candidate records.
4. Resumes are parsed using the resume parsing engine to extract structured information.
5. AI models analyze candidate skills and match them with recruiter job requirements.
6. Recruiters view ranked candidates through a web dashboard.

---

## 🛠 Tech Stack

| Layer | Technology | Purpose |
|------|------------|--------|
| Frontend | React.js | User interface and dashboards |
| Backend | FastAPI (Python) | APIs and business logic |
| Database | PostgreSQL | Candidate data storage |
| AI Processing | Python | Resume parsing, ranking, and matching |

---

## 📊 Data Flow

1. Candidate Data Collection  
   Candidate information is collected from resumes, job portals, and recruiter submissions.

2. Data Deduplication  
   Duplicate profiles are automatically detected and removed.

3. LinkedIn Verification  
   Candidate profiles are validated using LinkedIn profile data.

4. Resume Parsing  
   The system extracts structured information from resumes.

5. AI Candidate Matching  
   Candidates are ranked based on skill match and experience relevance.

6. Recruiter Dashboard  
   Recruiters view verified candidate profiles and ranked results.

---

## 🗄 Database Design

### Candidates Table
Stores candidate personal information, contact details, and unique identifiers.

### Verification Data Table
Contains verified LinkedIn profile attributes such as education, skills, and work experience.

### Resumes Table
Stores parsed resume content and metadata extracted by the resume parsing engine.

---

## 🎯 Objectives

- Automate candidate data management.
- Reduce manual verification effort.
- Enable AI-driven candidate ranking.
- Provide centralized candidate insights.

---

## 💡 Future Improvements

- Integration with job portals (LinkedIn, Indeed).
- AI-based interview scheduling.
- Candidate sentiment analysis.
- Automated recruiter recommendations.
