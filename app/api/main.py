from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import CORS_ORIGINS
from app.models.database import init_db, purge_expired_sessions
from app.api.routes.interview import router as interview_router
from app.api.routes.resume import router as resume_router
from app.api.routes.results import router as results_router

app = FastAPI(
    title="AI Interviewer API",
    version="1.0",
    description="Resume-aware mock interview backend with Groq evaluation.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()
purge_expired_sessions()
app.include_router(interview_router)
app.include_router(resume_router)
app.include_router(results_router)


@app.get("/health")
def health():
    return {"status": "ok", "service": "AI Interviewer"}
