"""Streamlit login and account-creation pages."""

from pathlib import Path

import streamlit as st

from app.models.database import SessionLocal
from app.services.auth_service import (
    authenticate_user,
    create_account,
)


AUTH_CSS_PATH = Path(__file__).resolve().parent / "static" / "auth.css"


def _activate_user(user_id: int, email: str) -> None:
    st.session_state.clear()
    st.session_state["auth_user_id"] = user_id
    st.session_state["auth_email"] = email
    st.query_params["view"] = "dashboard"
    st.rerun()


def render_auth_page(mode: str = "login") -> None:
    is_signup = mode == "signup"
    st.set_page_config(
        page_title="Create account" if is_signup else "Log in",
        page_icon="AI",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    st.markdown(
        f"<style>{AUTH_CSS_PATH.read_text(encoding='utf-8')}</style>",
        unsafe_allow_html=True,
    )

    if is_signup:
        intro_col, auth_col = st.columns([1, 1], gap="large")
        with intro_col:
            st.markdown(
                '<a class="auth-brand" href="?view=landing" target="_top">'
                '<span class="auth-brand-mark">AI</span><span>AI Interviewer</span></a>',
                unsafe_allow_html=True,
            )
            st.markdown(
                '<section class="auth-welcome">'
                '<h1 class="auth-welcome-title">Create a stronger first impression.</h1>'
                '<p class="auth-welcome-copy">Create your free account to begin personalized interview practice.</p>'
                '<ul class="auth-benefits">'
                '<li>Practice with personalized interview questions</li>'
                '<li>Choose video or text interview mode</li>'
                '<li>Get focused feedback and a clear next step</li>'
                '</ul></section>',
                unsafe_allow_html=True,
            )
    else:
        left, auth_col, right = st.columns([1, 1.8, 1])
        with auth_col:
            st.markdown(
                '<a class="auth-brand" href="?view=landing" target="_top">'
                '<span class="auth-brand-mark">AI</span><span>AI Interviewer</span></a>',
                unsafe_allow_html=True,
            )

    with auth_col:
        error_message = ""
        with st.form("create-account" if is_signup else "login"):
            if not is_signup:
                st.markdown(
                    '<div class="auth-eyebrow">INTERVIEW PREPARATION, MADE PERSONAL</div>',
                    unsafe_allow_html=True,
                )
            st.markdown(
                f'<h1 class="auth-title">{"Create your account" if is_signup else "Welcome back"}</h1>'
                f'<p class="auth-subtitle">{"It only takes a moment to get started." if is_signup else "Log in to continue your interview preparation."}</p>',
                unsafe_allow_html=True,
            )
            full_name = ""
            if is_signup:
                full_name = st.text_input("Full name", max_chars=100)
            email = st.text_input("Email address", autocomplete="email")
            password = st.text_input(
                "Password (8+ characters)" if is_signup else "Password",
                type="password",
                autocomplete="new-password" if is_signup else "current-password",
            )
            confirmation = ""
            if is_signup:
                confirmation = st.text_input(
                    "Confirm password",
                    type="password",
                    autocomplete="new-password",
                )
                st.caption("Use 8–128 characters.")
            submitted = st.form_submit_button(
                "Create account" if is_signup else "Log in",
                type="primary",
                use_container_width=True,
            )

        if submitted:
            db = SessionLocal()
            try:
                if is_signup:
                    if password != confirmation:
                        error_message = "Your passwords do not match."
                    else:
                        user = create_account(db, full_name, email, password)
                        _activate_user(user.id, user.email)
                else:
                    user = authenticate_user(db, email, password)
                    if user:
                        _activate_user(user.id, user.email)
                    else:
                        error_message = "Email or password is incorrect."
            except ValueError as exc:
                error_message = str(exc)
            finally:
                db.close()

        if error_message:
            st.error(error_message)

        if is_signup:
            st.markdown(
                '<div class="auth-switch">Already have an account? '
                '<a href="?view=login" target="_top">Log in</a></div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<div class="auth-switch">New to AI Interviewer? '
                '<a href="?view=signup" target="_top">Create an account</a></div>',
                unsafe_allow_html=True,
            )
        st.markdown(
            '<div class="auth-divider"><span>or explore first</span></div>'
            '<a class="auth-demo" href="?view=demo" target="_top">Try Demo <span>→</span></a>'
            '<p class="auth-demo-caption">Start an interview without creating an account.</p>'
            + (
                '<a class="auth-home" href="?view=landing" target="_top">Back to home</a>'
                if is_signup else ""
            ),
            unsafe_allow_html=True,
        )
