from datetime import datetime
import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.models.database import get_db, InterviewSession, ResumeProfile, InterviewTurn
from app.models.schemas import InterviewCreateRequest, InterviewCreateResponse, AnswerRequest
from app.services.question_service import generate_plan
from app.models.schemas import ResumeProfileSchema
from app.config import INTERVIEW_QUESTION_COUNT
from app.services.interview_service import save_answer
from app.services.groq_service import groq_json
from app.services.groq_service import _read_prompt
from app.services.avatar import create_video_session, BeyondPresenceUnavailableError
from uuid import uuid4

router = APIRouter(tags=["interviews"])


@router.post("/api/interviews", response_model=InterviewCreateResponse)
def create_interview(payload: InterviewCreateRequest, db: Session = Depends(get_db)):
    name = payload.candidate_name.strip()
    role = payload.target_role.strip()
    if not name or not role:
        raise HTTPException(422, "Candidate name and target role are required.")
    session = InterviewSession(
        id=str(uuid4()),
        candidate_name=name,
        target_role=role,
        job_description=payload.job_description,
        interview_mode=payload.interview_mode,
        status="created",
    )
    db.add(session)
    db.commit()
    return InterviewCreateResponse(
        session_id=session.id,
        candidate_name=session.candidate_name,
        target_role=session.target_role,
        status=session.status,
    )


def get_session(db: Session, session_id: str) -> InterviewSession:
    session = db.query(InterviewSession).filter(InterviewSession.id == session_id).first()
    if not session:
        raise HTTPException(404, "Interview session not found.")
    return session


@router.post("/api/interviews/{session_id}/plan")
def create_plan(session_id: str, count: int = INTERVIEW_QUESTION_COUNT, db: Session = Depends(get_db)):
    session = get_session(db, session_id)
    record = db.query(ResumeProfile).filter(ResumeProfile.session_id == session_id).order_by(ResumeProfile.id.desc()).first()
    if not record:
        raise HTTPException(400, "Confirm a resume profile before generating the interview plan.")
    profile_json = record.confirmed_profile_json or record.extracted_profile_json
    profile = ResumeProfileSchema.model_validate_json(profile_json)
    try:
        plan = generate_plan(profile, session.target_role, session.job_description or "", count=count)
    except Exception as exc:
        raise HTTPException(502, str(exc)) from exc
    db.query(InterviewTurn).filter(InterviewTurn.session_id == session_id).delete()
    for question in plan.questions:
        db.add(InterviewTurn(
            session_id=session_id,
            question_id=question.id,
            question_text=question.question,
            answer_text="",
            follow_up=False,
        ))
    session.status = "in_progress"
    db.commit()
    return plan.model_dump()


@router.post("/api/interviews/{session_id}/answer")
def submit_answer(session_id: str, payload: AnswerRequest, db: Session = Depends(get_db)):
    get_session(db, session_id)
    turn = db.query(InterviewTurn).filter(
        InterviewTurn.session_id == session_id,
        InterviewTurn.question_id == payload.question_id,
        InterviewTurn.follow_up == False,
    ).first()
    if not turn:
        raise HTTPException(404, "Question not found in this session.")
    save_answer(db, session_id, payload.question_id, turn.question_text, payload.answer, False)
    planned = db.query(InterviewTurn).filter(
        InterviewTurn.session_id == session_id,
        InterviewTurn.follow_up == False,
    ).order_by(InterviewTurn.id).all()
    index = next((i for i, item in enumerate(planned) if item.question_id == payload.question_id), -1)
    next_turn = planned[index + 1] if index >= 0 and index + 1 < len(planned) else None
    return {
        "saved": True,
        "next_question": {"id": next_turn.question_id, "question": next_turn.question_text} if next_turn else None,
        "follow_up": None,
        "completed": next_turn is None,
        "progress": min(len(planned), index + 1),
    }


@router.post("/api/interviews/{session_id}/end")
def end_interview(session_id: str, db: Session = Depends(get_db)):
    session = get_session(db, session_id)
    session.status = "completed"
    session.completed_at = datetime.utcnow()
    db.commit()
    return {"session_id": session_id, "status": session.status, "completed": True}


@router.post("/api/video/session")
def video_session(session_id: str, db: Session = Depends(get_db)):
    get_session(db, session_id)
    try:
        data = create_video_session(session_id)
        return data
    except BeyondPresenceUnavailableError as exc:
        raise HTTPException(503, str(exc)) from exc


@router.post("/api/video/webhook")
def video_webhook(payload: dict):
    return {"received": True}

