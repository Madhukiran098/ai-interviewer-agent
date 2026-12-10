from app.models.schemas import ResumeProfileSchema
from app.services import project_service


def test_project_suggestion_is_validated(monkeypatch):
    monkeypatch.setattr(
        project_service,
        "groq_json",
        lambda *args: {
            "title": "Personal Finance Dashboard",
            "role_fit": "Builds practical finance and data-analysis skills.",
            "project_brief": "Create a dashboard to track spending.",
            "recommended_stack": "Python\nStreamlit\nSQLite",
            "core_features": ["Import transactions", "Show spending summaries"],
            "skills_practiced": ["Data cleaning", "Financial analysis"],
            "completion_criteria": ["Document setup", "Test calculations"],
            "resume_bullet_template": (
                "Built [project] using [tools] to [measured result after completion]."
            ),
        },
    )
    suggestion = project_service.suggest_resume_project(
        "Finance Analyst",
        ResumeProfileSchema(skills=["Excel"]),
        ["Use more evidence when explaining analytical decisions."],
    )
    assert suggestion.title == "Personal Finance Dashboard"
    assert suggestion.recommended_stack == ["Python", "Streamlit", "SQLite"]
    assert "[measured result after completion]" in suggestion.resume_bullet_template
