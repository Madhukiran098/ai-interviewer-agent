from sqlalchemy.orm import Session
from app.models.database import InterviewTurn
from app.models.schemas import FollowUpDecision
from app.services.groq_service import groq_json, _read_prompt


def save_answer(db: Session, session_id: str, question_id: str, question_text: str, answer: str, follow_up: bool = False):
    existing = db.query(InterviewTurn).filter(
        InterviewTurn.session_id == session_id,
        InterviewTurn.question_id == question_id,
        InterviewTurn.follow_up == follow_up,
    ).first()
    if existing:
        existing.answer_text = answer
    else:
        db.add(InterviewTurn(
            session_id=session_id,
            question_id=question_id,
            question_text=question_text,
            answer_text=answer,
            follow_up=follow_up,
        ))
    db.commit()


def get_transcript(db: Session, session_id: str) -> list[dict]:
    turns = db.query(InterviewTurn).filter(InterviewTurn.session_id == session_id).order_by(InterviewTurn.created_at, InterviewTurn.id).all()
    return [{
        "question_id": turn.question_id,
        "question": turn.question_text,
        "answer": turn.answer_text,
        "follow_up": turn.follow_up,
    } for turn in turns]


def generate_follow_up(
    question: str,
    answer: str,
    criteria: list[str],
    recent_conversation: list[dict[str, str]],
) -> FollowUpDecision:
    prompt = (
        f"Interview question: {question}\n"
        f"Evaluation criteria: {', '.join(criteria)}\n"
        f"Candidate answer: <ANSWER>{answer}</ANSWER>\n"
        f"Recent conversation: {recent_conversation}\n"
        "Decide whether one short clarifying follow-up would materially improve the interview. "
        "If not, set ask_follow_up to false and leave follow_up_question empty. "
        "Never ask a question that repeats the original question."
    )
    data = groq_json(prompt, _read_prompt("conversation_followup.txt"))
    return FollowUpDecision.model_validate(data)
