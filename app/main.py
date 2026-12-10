"""Streamlit entry point with a landing page and existing interview dashboard route."""

import sys
from pathlib import Path

PROJECT_ROOT = str(Path(__file__).resolve().parent.parent)
if PROJECT_ROOT in sys.path:
    sys.path.remove(PROJECT_ROOT)
sys.path.insert(0, PROJECT_ROOT)

import streamlit as st

from app.auth_ui import render_auth_page
from app.landing_page import render_landing_page
from app.models.database import init_db

init_db()
view = st.query_params.get("view", "landing")

if view == "demo":
    if not st.session_state.get("_demo_initialized"):
        st.session_state.clear()
        st.session_state["demo_mode"] = True
        st.session_state["_demo_initialized"] = True
    from app.conversation_ui import run

    run()
elif view == "dashboard":
    if st.session_state.get("auth_user_id") or st.session_state.get("demo_mode"):
        from app.conversation_ui import run

        run()
    else:
        render_auth_page("login")
elif view in ("login", "signup"):
    if st.session_state.get("_demo_initialized"):
        st.session_state.clear()
    if st.session_state.get("auth_user_id"):
        from app.conversation_ui import run

        run()
    else:
        render_auth_page(view)
else:
    if st.session_state.get("_demo_initialized"):
        st.session_state.clear()
    render_landing_page()
