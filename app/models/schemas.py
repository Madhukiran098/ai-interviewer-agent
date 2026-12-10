from typing import List, Optional, Literal
from pydantic import BaseModel, Field, field_validator


class InterviewCreateRequest(BaseModel):
    candidate_name: str = Field(min_length=1)
    target_role: str = Field(min_length=1)
    job_description: Optional[str] = None
    interview_mode: Literal["text", "video"] = "text"

    @field_validator("candidate_name", "target_role")
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("Required text cannot be blank.")
        return value.strip()


class InterviewCreateResponse(BaseModel):
    session_id: str
    candidate_name: str
    target_role: str
    status: str


class EducationItem(BaseModel):
    qualification: str = ""
    institution: str = ""
    year: Optional[int | str] = None


class ExperienceItem(BaseModel):
    role: str = ""
    organisation: str = ""
    duration: str = ""
    responsibilities: List[str] = Field(default_factory=list)


class ProjectItem(BaseModel):
    name: str = ""
    description: str = ""
    technologies: List[str] = Field(default_factory=list)


class ResumeProfileSchema(BaseModel):
    candidate_name: Optional[str] = None
    summary: str = ""
    education: List[EducationItem] = Field(default_factory=list)
    skills: List[str] = Field(default_factory=list)
    experience: List[ExperienceItem] = Field(default_factory=list)
    projects: List[ProjectItem] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
    tools: List[str] = Field(default_factory=list)
    achievements: List[str] = Field(default_factory=list)
    missing_information: List[str] = Field(default_factory=list)


class ResumeAnalyzeResponse(BaseModel):
    session_id: str
    extracted_profile: ResumeProfileSchema
    extracted_text_preview: str


class ConfirmProfileRequest(BaseModel):
    profile: ResumeProfileSchema


class InterviewQuestion(BaseModel):
    id: str
    category: str
    question: str
    difficulty: str = "beginner"
    evaluation_criteria: List[str] = Field(default_factory=list)
    follow_up_allowed: bool = True

    @field_validator("evaluation_criteria", mode="before")
    @classmethod
    def normalize_evaluation_criteria(cls, value):
        if value is None:
            return []
        if isinstance(value, str):
            criteria = [item.strip() for item in value.splitlines() if item.strip()]
            return criteria or ([value.strip()] if value.strip() else [])
        return value


class InterviewPlan(BaseModel):
    questions: List[InterviewQuestion]
    expected_duration_minutes: int = 20


class AnswerRequest(BaseModel):
    question_id: str
    answer: str


class FollowUpDecision(BaseModel):
    acknowledgement: str = ""
    ask_follow_up: bool = False
    follow_up_question: str = ""


class AnswerResponse(BaseModel):
    saved: bool
    next_question: Optional[InterviewQuestion] = None
    follow_up: Optional[str] = None
    completed: bool = False
    progress: int = 0


class CategoryScores(BaseModel):
    relevance: float = Field(ge=0, le=100)
    knowledge_accuracy: float = Field(ge=0, le=100)
    examples_evidence: float = Field(ge=0, le=100)
    structure_clarity: float = Field(ge=0, le=100)
    problem_solving: float = Field(ge=0, le=100)


class AnswerEvaluation(BaseModel):
    question_id: str
    category_scores: CategoryScores
    evidence: List[str] = Field(default_factory=list)
    strengths: List[str] = Field(default_factory=list)
    improvements: List[str] = Field(default_factory=list)
    insufficient_evidence: bool = False
    question_score: float = 0

    @field_validator("evidence", "strengths", "improvements", mode="before")
    @classmethod
    def normalize_feedback_items(cls, value):
        if value is None:
            return []
        if isinstance(value, str):
            return [line.strip() for line in value.splitlines() if line.strip()]
        if isinstance(value, list):
            normalized = []
            for item in value:
                if isinstance(item, dict):
                    text_values = [
                        text.strip()
                        for text in item.values()
                        if isinstance(text, str) and text.strip()
                    ]
                    normalized.append(" — ".join(text_values) if text_values else item)
                else:
                    normalized.append(item)
            return normalized
        return value


class ResumeProjectSuggestion(BaseModel):
    title: str
    role_fit: str
    project_brief: str
    recommended_stack: List[str] = Field(default_factory=list)
    core_features: List[str] = Field(default_factory=list)
    skills_practiced: List[str] = Field(default_factory=list)
    completion_criteria: List[str] = Field(default_factory=list)
    resume_bullet_template: str

    @field_validator(
        "recommended_stack",
        "core_features",
        "skills_practiced",
        "completion_criteria",
        mode="before",
    )
    @classmethod
    def normalize_project_lists(cls, value):
        if value is None:
            return []
        if isinstance(value, str):
            return [line.strip() for line in value.splitlines() if line.strip()] or (
                [value.strip()] if value.strip() else []
            )
        if isinstance(value, list):
            normalized = []
            for item in value:
                if isinstance(item, dict):
                    text_values = [
                        text.strip()
                        for text in item.values()
                        if isinstance(text, str) and text.strip()
                    ]
                    normalized.append(" — ".join(text_values) if text_values else item)
                else:
                    normalized.append(item)
            return normalized
        return value


class ResultsResponse(BaseModel):
    session_id: str
    candidate_name: str
    target_role: str
    interview_date: str
    interview_mode: str
    overall_score: float
    category_scores: dict
    interpretation: str
    feedback_summary: str
    strengths: List[str]
    improvement_areas: List[str]
    suggested_topics: List[str]
    question_feedback: List[dict]
    transcript: List[dict]
    disclaimer: str
