from datetime import datetime, timedelta
import json
from sqlalchemy import create_engine, Column, Integer, Text, Float, DateTime, Boolean
from sqlalchemy.orm import declarative_base, sessionmaker
from app.config import DATABASE_URL, APP_RETENTION_DAYS

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


class InterviewSession(Base):
    __tablename__ = "interview_sessions"
    id = Column(Text, primary_key=True)
    candidate_name = Column(Text, nullable=False)
    target_role = Column(Text, nullable=False)
    job_description = Column(Text, nullable=True)
    interview_mode = Column(Text, nullable=False, default="text")
    status = Column(Text, nullable=False, default="created")
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)


class ResumeProfile(Base):
    __tablename__ = "resume_profiles"
    id = Column(Integer, primary_key=True)
    session_id = Column(Text, nullable=False)
    extracted_profile_json = Column(Text, nullable=False)
    confirmed_profile_json = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)


class InterviewTurn(Base):
    __tablename__ = "interview_turns"
    id = Column(Integer, primary_key=True)
    session_id = Column(Text, nullable=False)
    question_id = Column(Text, nullable=False)
    question_text = Column(Text, nullable=False)
    answer_text = Column(Text, nullable=False, default="")
    follow_up = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)


class InterviewResult(Base):
    __tablename__ = "interview_results"
    id = Column(Integer, primary_key=True)
    session_id = Column(Text, nullable=False)
    overall_score = Column(Float, nullable=False)
    category_scores_json = Column(Text, nullable=False)
    feedback_json = Column(Text, nullable=False)
    report_text = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    full_name = Column(Text, nullable=False)
    email = Column(Text, nullable=False, unique=True, index=True)
    password_hash = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)


def init_db():
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def purge_expired_sessions():
    db = SessionLocal()
    try:
        cutoff = datetime.utcnow() - timedelta(days=APP_RETENTION_DAYS)
        old = db.query(InterviewSession).filter(InterviewSession.created_at < cutoff).all()
        for session in old:
            delete_session(db, session.id)
        db.commit()
    finally:
        db.close()


def delete_session(db, session_id: str):
    db.query(InterviewResult).filter(InterviewResult.session_id == session_id).delete()
    db.query(InterviewTurn).filter(InterviewTurn.session_id == session_id).delete()
    db.query(ResumeProfile).filter(ResumeProfile.session_id == session_id).delete()
    db.query(InterviewSession).filter(InterviewSession.id == session_id).delete()

