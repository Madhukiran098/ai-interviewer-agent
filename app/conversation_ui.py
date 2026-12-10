import json
import logging
import time
from datetime import datetime
from html import escape
from pathlib import Path
from uuid import uuid4

import streamlit as st

from app.config import (
    INTERVIEW_QUESTION_COUNT,
    MAX_RESUME_TEXT_CHARS,
    MAX_UPLOAD_SIZE_MB,
)
from app.models.database import (
    InterviewResult,
    InterviewSession,
    InterviewTurn,
    ResumeProfile,
    SessionLocal,
    delete_session,
    init_db,
)
from app.models.schemas import ResumeProfileSchema
from app.models.schemas import AnswerEvaluation
from app.services.beyond_presence_service import (
    BeyondPresenceUnavailableError,
    create_video_session,
)
from app.services.evaluation_service import evaluate_answer
from app.services.groq_service import GroqUnavailableError
from app.services.interview_service import generate_follow_up, save_answer
from app.services.project_service import suggest_resume_project
from app.services.question_service import generate_plan
from app.services.resume_service import analyze_resume, apply_profile_corrections
from app.services.scoring_service import aggregate_categories
from app.utils.pdf_utils import PDFValidationError, extract_pdf_text, validate_pdf_filename
from app.utils.security import contains_file_signature

LOGGER = logging.getLogger(__name__)

STATIC_DIR = Path(__file__).resolve().parent / "static"
CONVERSATION_CSS_PATH = STATIC_DIR / "conversation.css"
RITHIKA_AVATAR_PATH = STATIC_DIR / "rithika_avatar.svg"
TYPING_DELAY_SECONDS = 1.35


WELCOME = "What is your name?"


def _append_message(role: str, content: str) -> None:
    st.session_state.messages.append({"role": role, "content": content})


def _initialize() -> None:
    if "stage" in st.session_state:
        if "_rendered_message_count" not in st.session_state:
            st.session_state["_rendered_message_count"] = len(
                st.session_state.get("messages", [])
            )
        return
    st.session_state.stage = "name"
    st.session_state.messages = [{"role": "assistant", "content": WELCOME}]
    st.session_state["_rendered_message_count"] = 0
    st.session_state.profile = None
    st.session_state.plan = None
    st.session_state.question_index = 0
    st.session_state.session_id = None
    st.session_state.consent_given = False


def _new_interview() -> None:
    auth_state = {
        key: st.session_state[key]
        for key in ("auth_user_id", "auth_email", "demo_mode", "_demo_initialized")
        if key in st.session_state
    }
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    st.session_state.update(auth_state)
    _initialize()
    st.rerun()


def _render_chat_message(message: dict[str, str], show_typing: bool = False) -> None:
    if message["role"] == "assistant":
        with st.chat_message("Rithika", avatar=str(RITHIKA_AVATAR_PATH)):
            st.markdown(
                '<div class="message-author">Rithika</div>',
                unsafe_allow_html=True,
            )
            if show_typing:
                typing_indicator = st.empty()
                typing_indicator.markdown(
                    '<div class="typing-indicator" role="status">'
                    'Rithika is typing<span class="typing-dots" aria-hidden="true">...</span>'
                    '</div>',
                    unsafe_allow_html=True,
                )
                time.sleep(TYPING_DELAY_SECONDS)
                typing_indicator.empty()
            st.markdown(message["content"])
    else:
        with st.chat_message("You", avatar=":material/person:"):
            st.markdown(
                '<div class="message-author message-author-user">You</div>',
                unsafe_allow_html=True,
            )
            st.markdown(message["content"])


def _render_messages() -> None:
    rendered_count = st.session_state.get("_rendered_message_count", 0)
    for index, message in enumerate(st.session_state.messages):
        _render_chat_message(
            message,
            show_typing=index >= rendered_count and message["role"] == "assistant",
        )
        st.session_state["_rendered_message_count"] = index + 1


def _get_db():
    return SessionLocal()


def _render_profile(profile: ResumeProfileSchema) -> None:
    st.markdown("#### Resume details found")
    if profile.candidate_name:
        st.markdown(f"**Name in resume:** {profile.candidate_name}")
    if profile.summary:
        st.markdown(f"**Summary:** {profile.summary}")

    sections = [
        ("Education", [f"{item.qualification} — {item.institution} {item.year or ''}".strip(" —") for item in profile.education]),
        ("Skills", profile.skills),
        ("Work experience / internships", [
            f"{item.role} at {item.organisation} ({item.duration})".strip(" ()")
            for item in profile.experience
        ]),
        ("Projects", [f"{item.name}: {item.description}" for item in profile.projects]),
        ("Certifications", profile.certifications),
        ("Tools and technologies", profile.tools),
        ("Achievements", profile.achievements),
    ]
    for title, items in sections:
        st.markdown(f"**{title}**")
        if items:
            for item in items:
                st.markdown(f"- {item}")
        else:
            st.caption("No details found.")


def _save_profile(profile: ResumeProfileSchema) -> None:
    db = _get_db()
    try:
        record = (
            db.query(ResumeProfile)
            .filter(ResumeProfile.session_id == st.session_state.session_id)
            .order_by(ResumeProfile.id.desc())
            .first()
        )
        if record:
            record.confirmed_profile_json = profile.model_dump_json()
            db.commit()
    finally:
        db.close()
    st.session_state.profile = profile


def _start_text_interview() -> None:
    db = _get_db()
    try:
        session = db.query(InterviewSession).filter(
            InterviewSession.id == st.session_state.session_id
        ).first()
        if not session:
            st.error("This interview session could not be found. Start a new interview.")
            return
        session.interview_mode = "text"
        plan = generate_plan(
            st.session_state.profile,
            session.target_role,
            session.job_description or "",
            INTERVIEW_QUESTION_COUNT,
        )
        db.query(InterviewTurn).filter(
            InterviewTurn.session_id == st.session_state.session_id
        ).delete()
        for question in plan.questions:
            db.add(InterviewTurn(
                session_id=st.session_state.session_id,
                question_id=question.id,
                question_text=question.question,
                answer_text="",
                follow_up=False,
            ))
        session.status = "in_progress"
        db.commit()
    finally:
        db.close()
    st.session_state.plan = plan
    st.session_state.question_index = 0
    st.session_state.stage = "interview"
    _append_message(
        "assistant",
        f"Thanks, {st.session_state.candidate_name}. Let's begin. "
        f"Question 1 of {len(plan.questions)}: {plan.questions[0].question}",
    )
    st.rerun()


def _advance_question(acknowledgement: str = "") -> None:
    if acknowledgement:
        _append_message("assistant", acknowledgement)
    next_index = st.session_state.question_index + 1
    st.session_state.question_index = next_index
    questions = st.session_state.plan.questions
    if next_index >= len(questions):
        st.session_state.stage = "evaluation"
        _append_message(
            "assistant",
            "Thank you for completing the interview. I’ll review your answers and prepare your practice report now.",
        )
    else:
        question = questions[next_index]
        _append_message(
            "assistant",
            f"Question {next_index + 1} of {len(questions)}: {question.question}",
        )


def _handle_main_answer(answer: str) -> None:
    question = st.session_state.plan.questions[st.session_state.question_index]
    _append_message("user", answer)
    db = _get_db()
    try:
        save_answer(
            db,
            st.session_state.session_id,
            question.id,
            question.question,
            answer,
        )
    finally:
        db.close()

    history = [
        {"role": item["role"], "content": item["content"]}
        for item in st.session_state.messages[-8:]
    ]
    st.session_state.last_answer = {
        "question_id": question.id,
        "question": question.question,
        "answer": answer,
        "criteria": question.evaluation_criteria,
        "history": history,
    }
    with st.spinner("Thinking about your answer..."):
        decision = generate_follow_up(
            question.question,
            answer,
            question.evaluation_criteria,
            history,
        )
    if decision.ask_follow_up and question.follow_up_allowed and decision.follow_up_question.strip():
        if decision.acknowledgement.strip():
            _append_message("assistant", decision.acknowledgement.strip())
        _append_message("assistant", decision.follow_up_question.strip())
        st.session_state.pending_follow_up = decision.follow_up_question.strip()
        st.session_state.stage = "followup"
    else:
        _advance_question(decision.acknowledgement.strip())
    st.rerun()


def _retry_follow_up() -> None:
    saved = st.session_state.last_answer
    with st.spinner("Preparing a follow-up..."):
        decision = generate_follow_up(
            saved["question"],
            saved["answer"],
            saved["criteria"],
            saved["history"],
        )
    if decision.ask_follow_up and decision.follow_up_question.strip():
        if decision.acknowledgement.strip():
            _append_message("assistant", decision.acknowledgement.strip())
        _append_message("assistant", decision.follow_up_question.strip())
        st.session_state.pending_follow_up = decision.follow_up_question.strip()
        st.session_state.stage = "followup"
    else:
        _advance_question(decision.acknowledgement.strip())
    st.rerun()


def _evaluate_interview() -> bool:
    db = _get_db()
    try:
        session = db.query(InterviewSession).filter(
            InterviewSession.id == st.session_state.session_id
        ).first()
        if not session:
            st.error("This interview session could not be found.")
            return False
        turns = db.query(InterviewTurn).filter(
            InterviewTurn.session_id == st.session_state.session_id
        ).order_by(InterviewTurn.id).all()
        primary_turns = [turn for turn in turns if not turn.follow_up and turn.answer_text.strip()]
        if not primary_turns:
            st.warning("Submit at least one answer before requesting an evaluation.")
            if st.button("Return to interview"):
                st.session_state.stage = "interview"
                st.rerun()
            return False

        followups = {}
        for turn in turns:
            if turn.follow_up and turn.answer_text.strip():
                followups.setdefault(turn.question_id, []).append(
                    (turn.question_text, turn.answer_text)
                )

        evaluation_cache = st.session_state.setdefault("evaluation_cache", {})
        evaluations = []
        for turn in primary_turns:
            cached = evaluation_cache.get(turn.question_id)
            if cached:
                evaluations.append(AnswerEvaluation.model_validate(cached))
                continue
            question = next(
                (item for item in st.session_state.plan.questions if item.id == turn.question_id),
                None,
            )
            answer_parts = [f"Main answer: {turn.answer_text}"]
            for follow_up_question, follow_up_answer in followups.get(turn.question_id, []):
                answer_parts.append(
                    f"Follow-up question: {follow_up_question}\nFollow-up answer: {follow_up_answer}"
                )
            evaluation = evaluate_answer(
                turn.question_id,
                turn.question_text,
                question.evaluation_criteria if question else [],
                "\n\n".join(answer_parts),
            )
            evaluation_cache[turn.question_id] = evaluation.model_dump()
            evaluations.append(evaluation)

        question_data = []
        for evaluation in evaluations:
            detail = evaluation.model_dump()
            question = next(
                (item for item in st.session_state.plan.questions if item.id == evaluation.question_id),
                None,
            )
            detail["question"] = question.question if question else ""
            question_data.append({
                "category_scores": evaluation.category_scores.model_dump(),
                "evaluation": detail,
            })
        category_scores = aggregate_categories(question_data)
        overall_score = round(
            sum(item.question_score for item in evaluations) / len(evaluations),
            1,
        )
        strengths = list(dict.fromkeys(
            text for item in evaluations for text in item.strengths
        ))[:8]
        improvements = list(dict.fromkeys(
            text for item in evaluations for text in item.improvements
        ))[:8]
        feedback = {
            "strengths": strengths,
            "improvement_areas": improvements,
            "suggested_topics": improvements,
            "feedback_summary": (
                "Your answers were reviewed against the interview questions and their criteria. "
                "Use the suggestions below as practice guidance."
            ),
            "question_feedback": [item.model_dump() for item in evaluations],
        }
        session.status = "completed"
        session.completed_at = datetime.utcnow()
        db.query(InterviewResult).filter(
            InterviewResult.session_id == st.session_state.session_id
        ).delete()
        db.add(InterviewResult(
            session_id=st.session_state.session_id,
            overall_score=overall_score,
            category_scores_json=json.dumps(category_scores),
            feedback_json=json.dumps(feedback),
            report_text=(
                f"{session.candidate_name} - {session.target_role}\n"
                f"Overall practice score: {overall_score}/100"
            ),
        ))
        db.commit()
        st.session_state.stage = "results"
        _append_message(
            "assistant",
            "Your practice report is ready. This is AI-generated feedback, not a hiring decision.",
        )
        return True
    finally:
        db.close()


def _render_results() -> None:
    db = _get_db()
    try:
        session = db.query(InterviewSession).filter(
            InterviewSession.id == st.session_state.session_id
        ).first()
        result = db.query(InterviewResult).filter(
            InterviewResult.session_id == st.session_state.session_id
        ).order_by(InterviewResult.id.desc()).first()
        if not session or not result:
            st.warning("A saved interview report is not available.")
            return
        feedback = json.loads(result.feedback_json)
        category_scores = json.loads(result.category_scores_json)
        score = result.overall_score
        question_feedback = feedback.get("question_feedback", [])
        assessable_feedback = [
            item for item in question_feedback
            if not item.get("insufficient_evidence", False)
        ]
        feedback_needs_refresh = (
            not question_feedback
            or (bool(assessable_feedback) and not feedback.get("strengths"))
            or not feedback.get("improvement_areas")
            or not feedback.get("suggested_topics")
            or any(
                not item.get("strengths") or not item.get("improvements")
                for item in assessable_feedback
            )
        )
        if score >= 85:
            interpretation = "Strong response performance"
        elif score >= 70:
            interpretation = "Good; some improvements needed"
        elif score >= 55:
            interpretation = "Developing; practise key areas"
        else:
            interpretation = "Needs more preparation"

        left, right = st.columns([1, 2])
        with left:
            st.metric("Practice score", f"{score:.1f} / 100")
            st.caption(interpretation)
        with right:
            st.markdown(f"**Candidate:** {session.candidate_name}")
            st.markdown(f"**Target role:** {session.target_role}")
            st.markdown(
                f"**Interview date:** {result.created_at.strftime('%Y-%m-%d %H:%M')}"
            )

        st.markdown("### Category scores")
        columns = st.columns(len(category_scores))
        for column, (name, value) in zip(columns, category_scores.items()):
            column.metric(name.replace("_", " ").title(), f"{value:.1f}")

        strengths, improvements = st.columns(2)
        with strengths:
            st.markdown("### Strengths")
            for item in feedback.get("strengths", []):
                st.markdown(f"- {item}")
            if not feedback.get("strengths"):
                st.caption("No strengths were included in this saved evaluation.")
        with improvements:
            st.markdown("### Areas to improve")
            for item in feedback.get("improvement_areas", []):
                st.markdown(f"- {item}")
            if not feedback.get("improvement_areas"):
                st.caption("No improvement suggestions were included in this saved evaluation.")

        st.markdown("### Suggested topics to practise")
        for item in feedback.get("suggested_topics", []):
            st.markdown(f"- {item}")
        if not feedback.get("suggested_topics"):
            st.caption("No practice topics were included in this saved evaluation.")

        st.markdown("### Question-by-question feedback")
        for item in question_feedback:
            with st.expander(
                f"{item['question_id']} · {item.get('question_score', 0):.1f}/100"
            ):
                if item.get("question"):
                    st.markdown(f"**Question:** {item['question']}")
                category_scores = item.get("category_scores", {})
                if category_scores:
                    st.markdown("**Rubric scores**")
                    for category, value in category_scores.items():
                        st.markdown(f"- {category.replace('_', ' ').title()}: {value:.1f}/100")
                st.markdown("**Strengths**")
                for strength in item.get("strengths", []):
                    st.markdown(f"- {strength}")
                if not item.get("strengths"):
                    st.caption("No strength was included for this answer.")
                st.markdown("**Evidence**")
                for evidence in item.get("evidence", []):
                    st.markdown(f"- {evidence}")
                if not item.get("evidence"):
                    st.caption("No answer evidence was provided by the evaluator.")
                st.markdown("**Improvements**")
                for improvement in item.get("improvements", []):
                    st.markdown(f"- {improvement}")
                if not item.get("improvements"):
                    st.caption("No improvement suggestion was included for this answer.")
        if not question_feedback:
            st.info("This saved report has no question-level feedback.")
        if feedback_needs_refresh and st.button("Regenerate feedback from saved answers"):
            st.session_state.evaluation_cache = {}
            st.session_state.stage = "evaluation"
            st.rerun()

        st.markdown("### One project idea for your resume")
        project_suggestion = feedback.get("resume_project_suggestion")
        if project_suggestion:
            st.markdown(f"**{project_suggestion['title']}**")
            st.markdown(f"**Why it fits your role:** {project_suggestion['role_fit']}")
            st.write(project_suggestion["project_brief"])
            for label, key in (
                ("Recommended tools and technologies", "recommended_stack"),
                ("Core features to build", "core_features"),
                ("Skills you will practise", "skills_practiced"),
                ("How to know it is complete", "completion_criteria"),
            ):
                st.markdown(f"**{label}**")
                for item in project_suggestion.get(key, []):
                    st.markdown(f"- {item}")
            st.markdown("**Resume bullet template — use only after completing the project**")
            st.code(project_suggestion["resume_bullet_template"])
            st.caption(
                "This is a project idea, not a claim about work you have already completed. "
                "Replace placeholders only with truthful details."
            )
        else:
            project_consent = st.checkbox(
                "I consent to sending my confirmed resume profile and interview feedback to Groq "
                "to generate one tailored project idea.",
                key="project_idea_consent",
            )
            if st.button(
                "Suggest one project",
                type="primary",
                disabled=not project_consent,
            ):
                profile_record = (
                    db.query(ResumeProfile)
                    .filter(ResumeProfile.session_id == st.session_state.session_id)
                    .order_by(ResumeProfile.id.desc())
                    .first()
                )
                if not profile_record:
                    st.error("The confirmed resume profile is unavailable for this session.")
                else:
                    try:
                        confirmed_profile = ResumeProfileSchema.model_validate_json(
                            profile_record.confirmed_profile_json
                            or profile_record.extracted_profile_json
                        )
                        with st.spinner("Preparing one project idea..."):
                            suggestion = suggest_resume_project(
                                session.target_role,
                                confirmed_profile,
                                feedback.get("improvement_areas", []),
                            )
                        feedback["resume_project_suggestion"] = suggestion.model_dump()
                        result.feedback_json = json.dumps(feedback)
                        db.commit()
                        st.rerun()
                    except (GroqUnavailableError, ValueError) as exc:
                        st.error(str(exc))
                    except Exception as exc:
                        LOGGER.error(
                            "Project suggestion failed with exception type %s",
                            type(exc).__name__,
                        )
                        st.error("The project suggestion could not be saved. Your interview report is unchanged.")

        st.markdown("### Conversation transcript")
        for message in st.session_state.messages:
            _render_chat_message(message)

        st.info(
            "This score is AI-generated practice feedback. It is not a recruitment "
            "decision or a scientifically validated employment assessment."
        )
        report_lines = [
            "AI INTERVIEWER — PRACTICE REPORT",
            f"Candidate: {session.candidate_name}",
            f"Target role: {session.target_role}",
            f"Overall score: {score:.1f}/100",
            f"Interpretation: {interpretation}",
            "",
            "Category scores:",
            *[f"{key}: {value:.1f}/100" for key, value in category_scores.items()],
            "",
            "Strengths:",
            *[f"- {text}" for text in feedback["strengths"]],
            "",
            "Areas to improve:",
            *[f"- {text}" for text in feedback["improvement_areas"]],
            "",
            "Question feedback:",
            *[
                f"{item['question_id']}: {item.get('question_score', 0):.1f}/100"
                for item in feedback["question_feedback"]
            ],
        ]
        if project_suggestion:
            report_lines.extend([
                "",
                "Project idea to build before adding to a resume:",
                project_suggestion["title"],
                project_suggestion["role_fit"],
                project_suggestion["project_brief"],
                "Recommended stack: " + ", ".join(project_suggestion.get("recommended_stack", [])),
                "Core features: " + "; ".join(project_suggestion.get("core_features", [])),
                "Completion criteria: " + "; ".join(project_suggestion.get("completion_criteria", [])),
                "Resume bullet template (use only after completion):",
                project_suggestion["resume_bullet_template"],
            ])
        st.download_button(
            "Download report",
            "\n".join(report_lines),
            file_name=f"ai-interviewer-{st.session_state.session_id[:8]}.txt",
            mime="text/plain",
        )
        if st.button("Print / Save as PDF"):
            st.components.v1.html("<script>window.print()</script>", height=0)
        if st.button("Delete saved interview data"):
            delete_session(db, st.session_state.session_id)
            db.commit()
            st.success("Saved interview data deleted.")
        if st.button("Start a new interview", type="primary"):
            _new_interview()
    finally:
        db.close()


def run() -> None:
    init_db()
    _initialize()
    st.set_page_config(
        page_title="AI Interviewer",
        page_icon="AI",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    st.markdown(
        f"<style>{CONVERSATION_CSS_PATH.read_text(encoding='utf-8')}</style>",
        unsafe_allow_html=True,
    )

    brand_col, account_col, new_col, session_col = st.columns([2.4, 1.4, 1.7, 1.7])
    with brand_col:
        st.markdown(
            '<div class="dashboard-brand">'
            '<span class="dashboard-brand-mark" aria-hidden="true">'
            '<svg viewBox="0 0 32 32"><rect x="3" y="5" width="26" height="20" rx="5"/>'
            '<path d="M10 12h12M10 17h8"/><circle cx="24" cy="17" r="2"/></svg>'
            '</span><span class="dashboard-brand-copy"><strong>AI Interviewer</strong>'
            '<small class="assistant-presence"><i></i>Rithika is online</small></span></div>',
            unsafe_allow_html=True,
        )
    with account_col:
        if st.session_state.get("auth_user_id"):
            account_label = "SIGNED IN AS"
            account_value = st.session_state.get("auth_email", "")
        else:
            account_label = "SESSION"
            account_value = "Demo practice"
        st.markdown(
            '<div class="account-meta">'
            f'<span class="account-meta-label">{account_label}</span>'
            f'<strong class="account-meta-value">{escape(str(account_value))}</strong>'
            '</div>',
            unsafe_allow_html=True,
        )
    with new_col:
        if st.button(
            "New interview",
            icon=":material/add:",
            type="secondary",
            use_container_width=True,
        ):
            _new_interview()
    with session_col:
        session_action = "Exit demo" if st.session_state.get("demo_mode") else "Log out"
        if st.session_state.get("demo_mode") or st.session_state.get("auth_user_id"):
            if st.button(
                session_action,
                icon=":material/logout:",
                type="secondary",
                use_container_width=True,
            ):
                st.session_state.clear()
                st.query_params["view"] = "landing"
                st.rerun()

    st.markdown(
        '<div class="trust-note">A supportive learning space to practise interview skills, '
        'build confidence, and grow with every conversation.</div>',
        unsafe_allow_html=True,
    )
    st.write("")
    _render_messages()

    stage = st.session_state.stage

    if stage == "name":
        name = st.chat_input("Type your name")
        if name and name.strip():
            st.session_state.candidate_name = name.strip()
            _append_message("user", name.strip())
            _append_message(
                "assistant",
                f"Nice to meet you, {escape(name.strip())}! Which job role are you applying for?",
            )
            st.session_state.stage = "role"
            st.rerun()

    elif stage == "role":
        role = st.chat_input("Type the job role")
        if role and role.strip():
            st.session_state.target_role = role.strip()
            _append_message("user", role.strip())
            session_id = str(uuid4())
            db = _get_db()
            try:
                db.add(InterviewSession(
                    id=session_id,
                    candidate_name=st.session_state.candidate_name,
                    target_role=st.session_state.target_role,
                    status="created",
                ))
                db.commit()
            finally:
                db.close()
            st.session_state.session_id = session_id
            _append_message(
                "assistant",
                "Great! Please upload your resume as a PDF so I can understand your qualifications, "
                "skills, education, and projects.",
            )
            st.session_state.stage = "resume"
            st.rerun()

    elif stage == "resume":
        st.markdown("#### Upload your resume in this conversation")
        st.caption(
            f"PDF only · maximum {MAX_UPLOAD_SIZE_MB} MB · scanned PDFs without selectable text are not supported."
        )
        resume_file = st.file_uploader(
            "Choose a PDF resume",
            type=["pdf"],
            key="resume_upload",
        )
        consent = st.checkbox(
            "I agree to send extracted resume text to Groq for analysis.",
            key="resume_consent",
        )
        if st.button(
            "Analyse resume",
            type="primary",
            disabled=resume_file is None or not consent,
        ):
            try:
                validate_pdf_filename(resume_file.name)
                content = resume_file.getvalue()
                if len(content) > MAX_UPLOAD_SIZE_MB * 1024 * 1024:
                    raise PDFValidationError(
                        f"The PDF is larger than {MAX_UPLOAD_SIZE_MB} MB. Please choose a smaller file."
                    )
                if not contains_file_signature(content):
                    raise PDFValidationError(
                        "The file contents do not look like a valid PDF. Please choose another file."
                    )
                text = extract_pdf_text(content, MAX_RESUME_TEXT_CHARS)
                st.session_state.consent_given = True
                with st.spinner("Reading your resume..."):
                    profile = analyze_resume(text)
                st.session_state.profile = profile
                db = _get_db()
                try:
                    db.add(ResumeProfile(
                        session_id=st.session_state.session_id,
                        extracted_profile_json=profile.model_dump_json(),
                        confirmed_profile_json=profile.model_dump_json(),
                    ))
                    db.commit()
                finally:
                    db.close()
                _append_message("user", f"Uploaded resume: {escape(resume_file.name)}")
                _append_message(
                    "assistant",
                    "Thank you! I've analysed your resume. I found your education, skills, and project details. "
                    "Let's confirm that the information is correct before starting your interview.",
                )
                st.session_state.stage = "profile"
                st.rerun()
            except (PDFValidationError, ValueError) as exc:
                st.error(str(exc))
            except GroqUnavailableError as exc:
                st.error(f"{exc} Your uploaded PDF has not been saved.")
            except Exception:
                LOGGER.exception("Resume analysis failed unexpectedly")
                st.error(
                    "I couldn't analyse this resume right now because an unexpected error occurred. "
                    "Your uploaded PDF has not been saved."
                )

    elif stage == "profile":
        profile = st.session_state.profile
        with st.container(border=True):
            _render_profile(profile)
        with st.expander("Suggest a correction before confirming"):
            corrections = st.text_area(
                "Describe what is incorrect or missing",
                placeholder="For example: My degree is B.Com, not BBA.",
                key="profile_corrections",
            )
            if st.button("Apply my correction", disabled=not corrections.strip()):
                try:
                    with st.spinner("Applying your correction..."):
                        corrected = apply_profile_corrections(profile, corrections.strip())
                    st.session_state.profile = corrected
                    _save_profile(corrected)
                    _append_message("user", f"Correction: {escape(corrections.strip())}")
                    _append_message(
                        "assistant",
                        "I updated the profile using the correction you provided. Please review it once more.",
                    )
                    st.rerun()
                except Exception:
                    st.error("I couldn't apply that correction. Please check the wording and try again.")
        if st.button("The profile is correct — continue", type="primary"):
            _save_profile(profile)
            _append_message("user", "The profile is correct.")
            _append_message(
                "assistant",
                "How would you like to attend your interview: Text Interview or Video Interview?",
            )
            st.session_state.stage = "mode"
            st.rerun()

    elif stage == "mode":
        text_col, video_col = st.columns(2)
        with text_col:
            st.markdown("**Text Interview**")
            st.caption("Answer by typing. Groq can ask follow-ups and evaluate your transcript.")
            if st.button("Choose Text Interview", type="primary", use_container_width=True):
                try:
                    _start_text_interview()
                except (GroqUnavailableError, ValueError) as exc:
                    st.error(str(exc))
                except Exception as exc:
                    LOGGER.error(
                        "Interview preparation failed with exception type %s",
                        type(exc).__name__,
                    )
                    st.error(
                        "I couldn't save or prepare the interview. Your existing interview data was not "
                        "replaced. Check the terminal for a database or application error, then retry."
                    )
        with video_col:
            st.markdown("**Video Interview**")
            st.caption("Opens your configured Beyond Presence Managed Agent with camera and microphone.")
            video_consent = st.checkbox(
                "I agree to Beyond Presence processing my live audio/video.",
                key="video_consent",
            )
            if st.button(
                "Choose Video Interview",
                use_container_width=True,
                disabled=not video_consent,
            ):
                try:
                    video = create_video_session(st.session_state.session_id)
                    db = _get_db()
                    try:
                        session = db.query(InterviewSession).filter(
                            InterviewSession.id == st.session_state.session_id
                        ).first()
                        session.interview_mode = "video"
                        db.commit()
                    finally:
                        db.close()
                    st.session_state.video_embed_url = video["embed_url"]
                    st.session_state.stage = "video"
                    _append_message(
                        "assistant",
                        "Your Beyond Presence video interviewer is ready below.",
                    )
                    st.rerun()
                except BeyondPresenceUnavailableError as exc:
                    st.warning(f"{exc} Text Interview is available below.")
        st.caption(
            "Beyond Presence Managed Agents are configured in Beyond Presence Studio. "
            "Video audio/transcripts are processed by that provider."
        )

    elif stage == "video":
        video_url = st.session_state.video_embed_url
        safe_url = escape(video_url, quote=True)
        st.link_button(
            "Start video interview in a new tab",
            video_url,
            icon=":material/open_in_new:",
            type="primary",
        )
        st.caption(
            "If the embedded player does not request camera or microphone access, "
            "open the interview above and allow access when your browser prompts you."
        )
        st.components.v1.html(
            f'<iframe src="{safe_url}" title="Beyond Presence interviewer" '
            'allow="autoplay; camera; microphone; fullscreen; picture-in-picture" allowfullscreen '
            'style="width:100%;height:650px;border:0;border-radius:16px;background:#fff"></iframe>',
            height=670,
            scrolling=False,
        )
        if st.button("Switch to scored Text Interview", type="primary"):
            try:
                _start_text_interview()
            except Exception:
                st.error("I couldn't prepare the text interview. Check Groq configuration and retry.")

    elif stage == "interview":
        plan = st.session_state.plan
        index = st.session_state.question_index
        st.progress(
            min((index + 1) / len(plan.questions), 1.0),
            text=f"Question {index + 1} of {len(plan.questions)}",
        )
        answer = st.chat_input("Type your answer")
        if answer and answer.strip():
            try:
                _handle_main_answer(answer.strip())
            except Exception:
                st.session_state.stage = "interview_error"
                _append_message(
                    "assistant",
                    "I saved your answer, but Groq could not prepare a follow-up right now. "
                    "You can retry or continue to the next planned question.",
                )
                st.rerun()
        if st.button("End interview and review answers"):
            st.session_state.stage = "evaluation"
            _append_message(
                "assistant",
                "You ended the interview. I’ll evaluate the answers you submitted.",
            )
            st.rerun()

    elif stage == "followup":
        answer = st.chat_input("Answer the follow-up")
        if answer and answer.strip():
            question_id = st.session_state.last_answer["question_id"]
            db = _get_db()
            try:
                save_answer(
                    db,
                    st.session_state.session_id,
                    question_id,
                    st.session_state.pending_follow_up,
                    answer.strip(),
                    follow_up=True,
                )
            finally:
                db.close()
            _append_message("user", answer.strip())
            st.session_state.pending_follow_up = None
            _advance_question()
            st.rerun()
        if st.button("End interview and review answers"):
            st.session_state.stage = "evaluation"
            _append_message(
                "assistant",
                "You ended the interview. I’ll evaluate the answers you submitted.",
            )
            st.rerun()

    elif stage == "interview_error":
        retry_col, continue_col = st.columns(2)
        with retry_col:
            if st.button("Retry follow-up"):
                try:
                    _retry_follow_up()
                except Exception:
                    st.error("Groq is still unavailable. Your answer is saved; you can continue without a follow-up.")
        with continue_col:
            if st.button("Continue to next question", type="primary"):
                _advance_question("Let's continue with the next question.")
                st.session_state.stage = "interview"
                st.rerun()

    elif stage == "evaluation":
        with st.spinner("Evaluating the answers you submitted..."):
            try:
                completed = _evaluate_interview()
                if completed:
                    st.rerun()
            except GroqUnavailableError as exc:
                cached_count = len(st.session_state.get("evaluation_cache", {}))
                st.error(
                    f"Groq could not evaluate the next answer: {exc}"
                )
                if cached_count:
                    st.caption(
                        f"{cached_count} answer(s) were already evaluated and are saved for this browser session. "
                        "A retry will continue from the next answer."
                    )
                if st.button("Retry evaluation", type="primary"):
                    st.rerun()
            except ValueError as exc:
                st.error(f"An evaluation response could not be used: {exc}")
                if st.button("Retry evaluation", type="primary"):
                    st.rerun()
            except Exception as exc:
                LOGGER.error(
                    "Interview evaluation failed with exception type %s",
                    type(exc).__name__,
                )
                st.error(
                    "The evaluation failed inside the application. Your answers remain saved. "
                    "Check the terminal for the exception type."
                )
                if st.button("Retry evaluation", type="primary"):
                    st.rerun()

    elif stage == "results":
        _render_results()

