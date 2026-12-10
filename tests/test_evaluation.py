import pytest
from app.models.schemas import AnswerEvaluation
from app.services import evaluation_service


def test_invalid_evaluation_identifies_field_without_showing_answer(monkeypatch):
    monkeypatch.setattr(
        evaluation_service,
        "groq_json",
        lambda *args: {
            "question_id": "Q1",
            "category_scores": {
                "relevance": 75,
                "knowledge_accuracy": 70,
                "examples_evidence": 60,
                "structure_clarity": 80,
            },
        },
    )
    with pytest.raises(ValueError, match="problem_solving") as error:
        evaluation_service.evaluate_answer(
            "Q1",
            "Explain your approach.",
            ["Explain the approach"],
            "private candidate answer",
        )
    assert "private candidate answer" not in str(error.value)


def test_missing_feedback_uses_transparent_rubric_guidance(monkeypatch):
    monkeypatch.setattr(
        evaluation_service,
        "groq_json",
        lambda *args: {
            "question_id": "Q1",
            "category_scores": {
                "relevance": 75,
                "knowledge_accuracy": 70,
                "examples_evidence": 60,
                "structure_clarity": 80,
                "problem_solving": 40,
            },
            "evidence": ["The answer described the project goal."],
            "strengths": [],
            "improvements": [],
            "insufficient_evidence": False,
        },
    )
    result = evaluation_service.evaluate_answer(
        "Q1",
        "Explain your project.",
        ["Describe your contribution"],
        "It helped track expenses.",
    )
    assert "structure clarity" in result.strengths[0]
    assert "problem solving" in result.improvements[0]
    assert "Describe your contribution" in result.improvements[0]


def test_evaluation_accepts_evidence_objects_as_readable_text():
    evaluation = AnswerEvaluation.model_validate({
        "question_id": "Q1",
        "category_scores": {
            "relevance": 75,
            "knowledge_accuracy": 70,
            "examples_evidence": 60,
            "structure_clarity": 80,
            "problem_solving": 40,
        },
        "evidence": [
            {"claim": "Described the goal", "quote": "It helped track expenses."},
            {"text": "Used Python"},
        ],
        "strengths": [{"text": "Explained the project objective"}],
        "improvements": [{"suggestion": "Describe personal contribution"}],
    })
    assert evaluation.evidence == [
        "Described the goal — It helped track expenses.",
        "Used Python",
    ]
    assert evaluation.strengths == ["Explained the project objective"]
    assert evaluation.improvements == ["Describe personal contribution"]
