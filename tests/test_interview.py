from app.models.schemas import InterviewCreateRequest, InterviewQuestion
from pydantic import ValidationError
import pytest
from app.services.interview_service import generate_follow_up
from app.services.groq_service import _friendly_error_message


def test_blank_candidate_fields_are_rejected():
    with pytest.raises(ValidationError):
        InterviewCreateRequest(candidate_name=" ", target_role="Python Developer")


def test_video_mode_is_accepted():
    request = InterviewCreateRequest(
        candidate_name="Test Candidate",
        target_role="Python Developer",
        interview_mode="video",
    )
    assert request.interview_mode == "video"


def test_question_accepts_criteria_returned_as_one_string():
    question = InterviewQuestion(
        id="Q1",
        category="resume",
        question="Tell me about your project.",
        evaluation_criteria="Explains the goal and their contribution",
    )
    assert question.evaluation_criteria == [
        "Explains the goal and their contribution"
    ]


def test_question_preserves_criteria_list():
    question = InterviewQuestion(
        id="Q1",
        category="resume",
        question="Tell me about your project.",
        evaluation_criteria=["Explains the goal", "Describes their contribution"],
    )
    assert question.evaluation_criteria == [
        "Explains the goal",
        "Describes their contribution",
    ]


def test_follow_up_service_validates_groq_decision(monkeypatch):
    from app.services import interview_service

    monkeypatch.setattr(
        interview_service,
        "groq_json",
        lambda *args: {
            "acknowledgement": "You described the project goal.",
            "ask_follow_up": True,
            "follow_up_question": "What part did you implement?",
        },
    )
    decision = generate_follow_up(
        "Tell me about your project.",
        "It helped track expenses.",
        ["Explain the objective", "Describe your contribution"],
        [],
    )
    assert decision.ask_follow_up is True
    assert decision.follow_up_question == "What part did you implement?"


def test_groq_error_messages_explain_common_configuration_problems():
    class UnauthorizedError(Exception):
        status_code = 401

    class ModelNotFoundError(Exception):
        status_code = 404

    assert "API key" in _friendly_error_message(UnauthorizedError("private details"))
    assert "catalogue" in _friendly_error_message(ModelNotFoundError("private details"))
    assert "private details" not in _friendly_error_message(UnauthorizedError("private details"))
