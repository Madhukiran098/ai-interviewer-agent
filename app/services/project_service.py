from pydantic import ValidationError
from app.models.schemas import ResumeProfileSchema, ResumeProjectSuggestion
from app.services.groq_service import groq_json, _read_prompt


def suggest_resume_project(
    target_role: str,
    profile: ResumeProfileSchema,
    improvement_areas: list[str],
) -> ResumeProjectSuggestion:
    prompt = (
        f"Target role: {target_role}\n"
        f"Confirmed resume profile:\n{profile.model_dump_json(indent=2)}\n"
        f"Interview improvement areas:\n{improvement_areas}"
    )
    data = groq_json(prompt, _read_prompt("resume_project_recommendation.txt"))
    try:
        return ResumeProjectSuggestion.model_validate(data)
    except ValidationError as exc:
        details = "; ".join(
            f"{'.'.join(str(part) for part in error['loc'])}: {error['msg']}"
            for error in exc.errors(include_input=False)
        )
        raise ValueError(f"The AI returned an invalid project suggestion ({details}).") from exc
