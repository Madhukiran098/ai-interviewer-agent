import json
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.models.database import get_db, InterviewSession, InterviewTurn, InterviewResult, delete_session
from app.services.evaluation_service import evaluate_answer
from app.services.scoring_service import aggregate_categories

router = APIRouter(tags=["results"])


@router.post("/api/interviews/{session_id}/evaluate")
def evaluate(session_id: str, db: Session = Depends(get_db)):
    interview = db.query(InterviewSession).filter(InterviewSession.id == session_id).first()
    if not interview:
        raise HTTPException(404, "Interview session not found.")
    turns = db.query(InterviewTurn).filter(
        InterviewTurn.session_id == session_id,
        InterviewTurn.follow_up == False,
    ).order_by(InterviewTurn.id).all()
    evaluations = []
    criteria = ["Relevance", "Knowledge and accuracy", "Examples and evidence", "Structure and clarity", "Problem-solving"]
    for turn in turns:
        try:
            evaluation = evaluate_answer(turn.question_id, turn.question_text, criteria, turn.answer_text)
            evaluations.append(evaluation)
        except Exception as exc:
            raise HTTPException(502, str(exc)) from exc
    question_data = [{
        "category_scores": evaluation.category_scores.model_dump(),
        "evaluation": evaluation.model_dump(),
    } for evaluation in evaluations]
    category_scores = aggregate_categories(question_data)
    overall = round(sum(float(item["evaluation"]["question_score"]) for item in question_data) / len(question_data), 1) if question_data else 0.0
    strengths = []
    improvements = []
    suggested_topics = []
    for item in question_data:
        evaluation = item["evaluation"]
        strengths.extend(evaluation["strengths"])
        improvements.extend(evaluation["improvements"])
    for text in improvements:
        suggested_topics.append(text)
    strengths = list(dict.fromkeys(strengths))[:8]
    improvements = list(dict.fromkeys(improvements))[:8]
    feedback_summary = "The candidate demonstrated several relevant ideas. Review the improvement suggestions to make answers more complete and evidence-based."
    if not evaluations:
        feedback_summary = "No completed answers were available for assessment."
    interview.status = "completed"
    interview.completed_at = datetime.utcnow()
    db.query(InterviewResult).filter(InterviewResult.session_id == session_id).delete()
    report_text = f"{interview.candidate_name} - {interview.target_role}\nOverall practice score: {overall}/100\n"
    result = InterviewResult(
        session_id=session_id,
        overall_score=overall,
        category_scores_json=json.dumps(category_scores),
        feedback_json=json.dumps({
            "strengths": strengths,
            "improvement_areas": improvements,
            "suggested_topics": suggested_topics,
            "feedback_summary": feedback_summary,
            "question_feedback": [item["evaluation"] for item in question_data],
        }),
        report_text=report_text,
    )
    db.add(result)
    db.commit()
    return get_results(db, session_id)


@router.get("/api/interviews/{session_id}/results")
def get_results(session_id: str, db: Session = Depends(get_db)):
    interview = db.query(InterviewSession).filter(InterviewSession.id == session_id).first()
    if not interview:
        raise HTTPException(404, "Interview session not found.")
    result = db.query(InterviewResult).filter(InterviewResult.session_id == session_id).order_by(InterviewResult.id.desc()).first()
    if not result:
        raise HTTPException(404, "Results are not available yet.")
    category_scores = json.loads(result.category_scores_json)
    feedback = json.loads(result.feedback_json)
    transcript = [{
        "question_id": turn.question_id,
        "question": turn.question_text,
        "answer": turn.answer_text,
        "follow_up": turn.follow_up,
    } for turn in db.query(InterviewTurn).filter(
        InterviewTurn.session_id == session_id
    ).order_by(InterviewTurn.id).all()]
    overall = result.overall_score
    if overall >= 85:
        interpretation = "Strong response performance"
    elif overall >= 70:
        interpretation = "Good; some improvements needed"
    elif overall >= 55:
        interpretation = "Developing; practise key areas"
    else:
        interpretation = "Needs more preparation"
    return {
        "session_id": session_id,
        "candidate_name": interview.candidate_name,
        "target_role": interview.target_role,
        "interview_date": result.created_at.strftime("%Y-%m-%d %H:%M"),
        "interview_mode": interview.interview_mode,
        "overall_score": overall,
        "category_scores": category_scores,
        "interpretation": interpretation,
        "feedback_summary": feedback["feedback_summary"],
        "strengths": feedback["strengths"],
        "improvement_areas": feedback["improvement_areas"],
        "suggested_topics": feedback["suggested_topics"],
        "question_feedback": feedback["question_feedback"],
        "transcript": transcript,
        "disclaimer": "This is AI-generated practice feedback, not a hiring decision or scientifically validated employment assessment.",
    }


@router.delete("/api/interviews/{session_id}")
def delete_session_endpoint(session_id: str, db: Session = Depends(get_db)):
    if not db.query(InterviewSession).filter(InterviewSession.id == session_id).first():
        raise HTTPException(404, "Interview session not found.")
    delete_session(db, session_id)
    db.commit()
    return {"deleted": True, "session_id": session_id}
