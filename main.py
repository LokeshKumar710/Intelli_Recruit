from fastapi import FastAPI
from fastapi.responses import FileResponse
from pathlib import Path
from routers.upload import router as upload_router
from routers.login_signup import router as login_signup_router
from routers.analyze_resume import router as analyze_resume_router
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="IntelliRecruit API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],     
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(login_signup_router, prefix="/recruiters", tags=["Recruiters"])
app.include_router(upload_router, prefix="/candidates", tags=["Candidates"])

app.include_router(analyze_resume_router, prefix="/analysis", tags=["Resume Analysis"])


@app.get("/")
def serve_frontend_root():
    project_root = Path(__file__).resolve().parents[1]
    index_path = project_root / "frontend" / "index.html"
    return FileResponse(index_path)
