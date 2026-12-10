from pydantic import ValidationError
from app.models.schemas import InterviewPlan, ResumeProfileSchema
from app.services.groq_service import groq_json, _read_prompt


def generate_plan(profile: ResumeProfileSchema, target_role: str, job_description: str = "", count: int = 7) -> InterviewPlan:
    system_prompt = _read_prompt("question_generation.txt")
    prompt = (
        f"Target role: {target_role}\n"
        f"Job description: {job_description or 'Not provided'}\n"
        f"Difficulty: beginner-to-intermediate\n"
        f"Interview length: {count} questions\n"
        f"Confirmed resume profile:\n{profile.model_dump_json(indent=2)}"
    )
    data = groq_json(prompt, system_prompt)
    try:
        plan = InterviewPlan.model_validate(data)
        if not plan.questions:
            raise ValueError("No questions were generated.")
        plan.questions = plan.questions[:count]
        return plan
    except (ValidationError, ValueError) as exc:
        if isinstance(exc, ValidationError):
            details = "; ".join(
                f"{'.'.join(str(part) for part in error['loc'])}: {error['msg']}"
                for error in exc.errors(include_input=False)
            )
            raise ValueError(
                f"The AI returned an invalid interview plan ({details}). Please retry."
            ) from exc
        raise ValueError(f"The AI returned an invalid interview plan: {exc}") from exc

