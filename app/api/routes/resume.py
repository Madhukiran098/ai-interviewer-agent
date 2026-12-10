from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends
from sqlalchemy.orm import Session
from app.config import MAX_UPLOAD_SIZE_MB, MAX_RESUME_TEXT_CHARS
from app.models.database import InterviewSession, ResumeProfile
from app.models.schemas import ResumeProfileSchema
from app.services.resume_service import analyze_resume
from app.utils.pdf_utils import extract_pdf_text, validate_pdf_filename, PDFValidationError
from app.utils.security import contains_file_signature
from app.models.database import get_db

router = APIRouter(prefix="/api/resume", tags=["resume"])


@router.post("/analyze")
async def analyze_resume_endpoint(
    session_id: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    session = db.query(InterviewSession).filter(InterviewSession.id == session_id).first()
    if not session:
        raise HTTPException(404, "Interview session not found.")
    validate_pdf_filename(file.filename or "")
    content = await file.read(MAX_UPLOAD_SIZE_MB * 1024 * 1024 + 1)
    if len(content) > MAX_UPLOAD_SIZE_MB * 1024 * 1024:
        raise HTTPException(413, f"PDF exceeds the {MAX_UPLOAD_SIZE_MB} MB upload limit.")
    if not contains_file_signature(content):
        raise HTTPException(400, "The file contents are not a valid PDF.")
    try:
        text = extract_pdf_text(content, MAX_RESUME_TEXT_CHARS)
    except PDFValidationError as exc:
        raise HTTPException(400, str(exc)) from exc
    try:
        profile = analyze_resume(text)
    except Exception as exc:
        raise HTTPException(502, str(exc)) from exc
    record = ResumeProfile(
        session_id=session_id,
        extracted_profile_json=profile.model_dump_json(),
        confirmed_profile_json=profile.model_dump_json(),
    )
    db.add(record)
    db.commit()
    return {
        "session_id": session_id,
        "extracted_profile": profile.model_dump(),
        "extracted_text_preview": text[:500],
    }


@router.post("/{session_id}/confirm")
def confirm_profile(session_id: str, profile: ResumeProfileSchema, db: Session = Depends(get_db)):
    record = db.query(ResumeProfile).filter(ResumeProfile.session_id == session_id).order_by(ResumeProfile.id.desc()).first()
    if not record:
        raise HTTPException(404, "Resume profile not found.")
    record.confirmed_profile_json = profile.model_dump_json()
    db.commit()
    return {"session_id": session_id, "confirmed_profile": profile.model_dump()}
