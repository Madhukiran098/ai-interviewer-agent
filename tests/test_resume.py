import pytest
from app.models.schemas import ResumeProfileSchema
from app.services.resume_service import _normalize_profile_data
from app.utils.pdf_utils import extract_pdf_text, PDFValidationError


def test_profile_marks_missing_data_as_empty():
    profile = ResumeProfileSchema.model_validate({})
    assert profile.candidate_name is None
    assert profile.skills == []
    assert profile.projects == []


def test_empty_pdf_content_is_rejected():
    with pytest.raises(PDFValidationError):
        extract_pdf_text(b"", 12000)


def test_normalizes_null_and_wrapped_resume_fields():
    data = _normalize_profile_data({
        "profile": {
            "summary": None,
            "skills": "Python",
            "education": None,
            "projects": {
                "name": "Sample project",
                "technologies": "Python",
            },
        }
    })
    profile = ResumeProfileSchema.model_validate(data)
    assert profile.summary == ""
    assert profile.skills == ["Python"]
    assert profile.education == []
    assert profile.projects[0].technologies == ["Python"]


def test_analyze_resume_normalizes_string_education_and_certification_objects(monkeypatch):
    from app.services import resume_service

    monkeypatch.setattr(
        resume_service,
        "groq_json",
        lambda *args: {
            "education": [
                "BSc Computer Science",
                "Northwest University",
                "2022",
            ],
            "certifications": [
                {"name": "Cloud Fundamentals", "issuer": "Example Academy"},
                {"name": "Python Certificate"},
            ],
        },
    )

    profile = resume_service.analyze_resume("resume text")

    assert [item.qualification for item in profile.education] == [
        "BSc Computer Science",
        "Northwest University",
        "2022",
    ]
    assert all(item.institution == "" for item in profile.education)
    assert profile.certifications == [
        "Cloud Fundamentals — Example Academy",
        "Python Certificate",
    ]


def test_invalid_profile_error_names_field_without_resume_text(monkeypatch):
    from app.services import resume_service

    monkeypatch.setattr(resume_service, "groq_json", lambda *args: {"skills": 42})
    with pytest.raises(ValueError, match="skills") as error:
        resume_service.analyze_resume("private resume text")
    assert "private resume text" not in str(error.value)

