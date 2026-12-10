"""Premium landing page for the AI Interviewer Streamlit application."""

from textwrap import dedent
from pathlib import Path

import streamlit as st


BASE_DIR = Path(__file__).resolve().parent
CSS_PATH = BASE_DIR / "static" / "landing.css"


ICON = {
    "resume": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6M8 13h8M8 17h8M8 9h2"/></svg>',
    "spark": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m12 3 1.7 5.3L19 10l-5.3 1.7L12 17l-1.7-5.3L5 10l5.3-1.7zM19 17l.7 2.3L22 20l-2.3.7L19 23l-.7-2.3L16 20l2.3-.7z"/></svg>',
    "video": '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="6" width="13" height="12" rx="2"/><path d="m16 10 5-3v10l-5-3z"/></svg>',
    "chat": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M21 15a4 4 0 0 1-4 4H8l-5 3V7a4 4 0 0 1 4-4h10a4 4 0 0 1 4 4z"/><path d="M8 9h8M8 13h5"/></svg>',
    "report": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 3h16v18H4zM8 17v-4M12 17V9M16 17v-7"/></svg>',
    "roadmap": '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="5" cy="19" r="2"/><circle cx="19" cy="5" r="2"/><path d="M7 19h4a4 4 0 0 0 4-4V9a4 4 0 0 1 4-4"/></svg>',
    "check": '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="m8 12 2.5 2.5L16 9"/></svg>',
    "clock": '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>',
}


def _logo() -> str:
    return (
        '<span class="brand-mark" aria-hidden="true">'
        '<svg viewBox="0 0 32 32"><rect x="3" y="5" width="26" height="20" rx="5"/>'
        '<path d="M10 12h12M10 17h8"/><circle cx="24" cy="17" r="2"/></svg>'
        '</span><span>AI Interviewer</span>'
    )


def _dashboard_url() -> str:
    return "?view=dashboard"


def render_landing_page() -> None:
    st.set_page_config(
        page_title="AI Interviewer",
        page_icon="AI",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    st.markdown(f"<style>{CSS_PATH.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

    dashboard_url = _dashboard_url()
    login_url = "?view=login"
    signup_url = "?view=signup"
    demo_url = "?view=demo"
    html = f"""
    <div class="landing-shell">
      <header class="site-header">
        <div class="container nav-wrap">
          <a class="brand" href="?view=landing" target="_top" aria-label="AI Interviewer home">{_logo()}</a>
          <nav class="desktop-nav" aria-label="Primary navigation">
            <a href="#home">Home</a>
            <a href="#how-it-works">How It Works</a>
            <a href="#features">Features</a>
            <a href="#benefits">Benefits</a>
            <a href="#faq">FAQ</a>
          </nav>
          <div class="nav-actions">
            <a class="nav-login" href="{login_url}" target="_top">Log in</a>
            <a class="button button-demo" href="{demo_url}" target="_top">Try Demo</a>
            <a class="button button-primary nav-cta" href="{signup_url}" target="_top">Create account</a>
          </div>
          <details class="mobile-menu">
            <summary aria-label="Open navigation menu"><span></span><span></span><span></span></summary>
            <nav aria-label="Mobile navigation">
              <a href="#home">Home</a>
              <a href="#how-it-works">How It Works</a>
              <a href="#features">Features</a>
              <a href="#benefits">Benefits</a>
              <a href="#faq">FAQ</a>
              <a href="{login_url}" target="_top">Log in</a>
              <a class="button button-demo" href="{demo_url}" target="_top">Try Demo</a>
              <a class="button button-primary" href="{signup_url}" target="_top">Create account</a>
            </nav>
          </details>
        </div>
      </header>

      <main>
        <section class="hero" id="home">
          <div class="container hero-grid">
            <div class="hero-copy">
              <div class="eyebrow">AI-Powered Interview Preparation</div>
              <h1>Your Next Opportunity Starts With <span>One Interview.</span></h1>
              <p class="hero-lede">Practice real-world interviews with AI, discover your skill gaps, and get personalized feedback to become job-ready.</p>
              <div class="hero-actions">
                <a class="button button-primary button-large" href="{dashboard_url}" target="_top">Start Your Interview</a>
                <a class="button button-secondary button-large" href="#how-it-works">Explore How It Works</a>
                <a class="button button-demo button-large" href="{demo_url}" target="_top">Try Demo</a>
              </div>
              <div class="trust-list">
                <span>{ICON['clock']} 5-Minute Mock Interview</span>
                <span>{ICON['video']} Video or Text Interview</span>
                <span>{ICON['spark']} Personalized AI Feedback</span>
              </div>
            </div>

            <div class="preview-wrap" aria-label="AI Interviewer product preview">
              <div class="preview-card">
                <div class="preview-topbar">
                  <div class="preview-brand"><span class="mini-logo"></span>Interview Session</div>
                  <span class="preview-status">In progress</span>
                </div>
                <div class="preview-grid">
                  <div class="interviewer-panel">
                    <div class="avatar-stage">
                      <div class="avatar-head"></div>
                      <div class="avatar-body"></div>
                      <div class="live-pill">AI Interviewer</div>
                    </div>
                    <div class="question-preview">
                      <span>Question 3 of 7</span>
                      <strong>Tell me about a project that demonstrates your technical skills.</strong>
                      <div class="answer-line"></div>
                    </div>
                  </div>
                  <aside class="candidate-panel" aria-label="Candidate camera preview">
                    <div class="candidate-view">
                      <div class="candidate-heading"><span class="camera-live"></span>Candidate</div>
                      <div class="candidate-avatar">
                        <div class="candidate-avatar-head"></div>
                        <div class="candidate-avatar-body"></div>
                      </div>
                      <span class="candidate-name">You</span>
                    </div>
                    <div class="candidate-controls" aria-label="Camera and microphone on">
                      <span class="control-indicator"><i></i>Mic on</span>
                      <span class="control-indicator"><b></b>Camera on</span>
                    </div>
                  </aside>
                </div>
              </div>
              <div class="preview-caption">Illustrative interviewer and candidate views</div>
            </div>
          </div>
        </section>

        <section class="value-strip" aria-label="Platform benefits">
          <div class="container value-grid">
            <div>{ICON['resume']}<span>Resume-Based Questions</span></div>
            <div>{ICON['spark']}<span>AI-Powered Evaluation</span></div>
            <div>{ICON['roadmap']}<span>Personalized Recommendations</span></div>
            <div>{ICON['video']}<span>Video and Text Modes</span></div>
          </div>
        </section>

        <section class="section" id="how-it-works">
          <div class="container">
            <div class="section-heading">
              <div class="eyebrow">How it works</div>
              <h2>From Resume to Interview-Ready in 5 Minutes</h2>
              <p>Follow a simple process designed to help you understand your strengths and improve your interview performance.</p>
            </div>
            <div class="steps-grid">
              <article class="step">
                <div class="step-number">01</div>
                <h3>Set Your Career Goal</h3>
                <p>Enter your name, select or enter your target job role, and tailor every question to that role.</p>
              </article>
              <article class="step">
                <div class="step-number">02</div>
                <h3>Upload Your Resume</h3>
                <p>Upload a PDF for analysis of your skills, education, experience, and projects.</p>
              </article>
              <article class="step">
                <div class="step-number">03</div>
                <h3>Take Your AI Interview</h3>
                <p>Choose video or text mode and complete a focused, approximately five-minute mock interview.</p>
              </article>
              <article class="step">
                <div class="step-number">04</div>
                <h3>Get Your Performance Report</h3>
                <p>Review your score, answer feedback, missing skills, and one practical project recommendation.</p>
              </article>
            </div>
          </div>
        </section>

        <section class="section section-tinted" id="features">
          <div class="container">
            <div class="section-heading">
              <div class="eyebrow">Platform features</div>
              <h2>Everything You Need to Improve Your Interview Performance</h2>
            </div>
            <div class="features-grid">
              <article class="feature-card"><div class="feature-icon">{ICON['spark']}</div><h3>AI-Powered Interviewer</h3><p>An intelligent interviewer that asks relevant questions based on your target role and resume.</p></article>
              <article class="feature-card"><div class="feature-icon">{ICON['resume']}</div><h3>Resume-Based Personalization</h3><p>Resume details help create more relevant, role-specific interview questions.</p></article>
              <article class="feature-card"><div class="feature-icon">{ICON['video']}</div><h3>Video Interview Experience</h3><p>Practise with an AI-powered avatar through the Beyond Presence integration.</p></article>
              <article class="feature-card"><div class="feature-icon">{ICON['chat']}</div><h3>Text Interview Mode</h3><p>Complete a conversational interview by typing answers directly in the chat interface.</p></article>
              <article class="feature-card"><div class="feature-icon">{ICON['report']}</div><h3>Detailed Answer Evaluation</h3><p>Understand strengths, improvement areas, and how to answer with clearer evidence.</p></article>
              <article class="feature-card"><div class="feature-icon">{ICON['roadmap']}</div><h3>Personalized Career Roadmap</h3><p>Discover missing skills and receive one practical project to strengthen your profile.</p></article>
            </div>
          </div>
        </section>

        <section class="section score-section">
          <div class="container score-layout">
            <div class="section-heading align-left">
              <div class="eyebrow">Performance report</div>
              <h2>Don't Just Finish an Interview. Understand Your Performance.</h2>
              <p>Get actionable feedback that helps you improve after every interview.</p>
              <a class="button button-primary" href="{dashboard_url}" target="_top">View the Interview</a>
            </div>
            <div class="report-preview">
              <div class="report-header">
                <div><span>Sample Preview</span><strong>Interview practice report</strong></div>
                <div class="report-score">78<span>/100</span></div>
              </div>
              <div class="report-body">
                <div class="assessment-list">
                  <div><span>Answer-by-Answer Feedback</span><strong>7 responses</strong></div>
                  <div><span>Communication Assessment</span><strong>82</strong></div>
                  <div><span>Technical Knowledge</span><strong>74</strong></div>
                  <div><span>Relevance of Answers</span><strong>79</strong></div>
                </div>
                <div class="recommendations">
                  <div><small>Missing Skills</small><p>API integration<br>SQL query optimization</p></div>
                  <div><small>Recommended Next Project</small><p>Build a REST-backed analytics dashboard</p></div>
                </div>
              </div>
            </div>
          </div>
        </section>

        <section class="section mode-section">
          <div class="container">
            <div class="section-heading">
              <div class="eyebrow">Choose your format</div>
              <h2>Practice the Way You're Most Comfortable</h2>
            </div>
            <div class="mode-grid">
              <article class="mode-card video-mode">
                <div class="mode-icon">{ICON['video']}</div>
                <div><span class="mode-label">Video Interview</span><h3>Practise verbal responses</h3></div>
                <ul><li>Interact with an AI interviewer avatar</li><li>Experience a more realistic interview environment</li><li>Powered by Beyond Presence</li></ul>
                <a class="button button-primary" href="{dashboard_url}" target="_top">Start Interview</a>
              </article>
              <article class="mode-card">
                <div class="mode-icon">{ICON['chat']}</div>
                <div><span class="mode-label">Text Interview</span><h3>Focus on answer structure</h3></div>
                <ul><li>Answer questions through a chat interface</li><li>Review and refine your written responses</li><li>Receive the app-generated scorecard and answer feedback</li></ul>
                <a class="button button-secondary" href="{dashboard_url}" target="_top">Start Interview</a>
              </article>
            </div>
          </div>
        </section>

        <section class="section benefits-section" id="benefits">
          <div class="container benefits-layout">
            <div class="progress-visual" aria-label="Career progress illustration">
              <div class="progress-card">
                <div class="progress-card-head"><span>Career readiness</span><strong>Progress</strong></div>
                <div class="readiness-row"><span>Strengths</span><div><i style="width:78%"></i></div></div>
                <div class="readiness-row"><span>Skill gaps</span><div><i style="width:64%"></i></div></div>
                <div class="readiness-row"><span>Answer quality</span><div><i style="width:71%"></i></div></div>
                <div class="next-action"><span>Next recommended action</span><strong>Build a practical portfolio project</strong></div>
              </div>
            </div>
            <div>
              <div class="section-heading align-left"><div class="eyebrow">Career benefits</div><h2>Turn Interview Practice Into Career Progress.</h2></div>
              <div class="benefit-list">
                <article><span>01</span><div><h3>Identify Your Strengths</h3><p>Understand what you already do well.</p></div></article>
                <article><span>02</span><div><h3>Discover Skill Gaps</h3><p>Find skills you need for your target role.</p></div></article>
                <article><span>03</span><div><h3>Improve Your Answers</h3><p>Receive actionable feedback after each response.</p></div></article>
                <article><span>04</span><div><h3>Build With Purpose</h3><p>Get one practical project recommendation for your portfolio.</p></div></article>
              </div>
            </div>
          </div>
        </section>

        <section class="section faq-section" id="faq">
          <div class="container faq-layout">
            <div class="section-heading align-left"><div class="eyebrow">FAQ</div><h2>Common Questions</h2></div>
            <div class="faq-list">
              <details open><summary>What is AI Interviewer?</summary><p>AI Interviewer is a resume-aware mock interview practice application for students and job seekers.</p></details>
              <details><summary>How long does an interview take?</summary><p>The experience is designed to be focused and takes approximately five minutes, though it may vary by your answers.</p></details>
              <details><summary>Can I upload my resume?</summary><p>Yes. You can upload a text-readable PDF resume, review extracted details, and confirm them before the interview.</p></details>
              <details><summary>Can I choose between video and text interviews?</summary><p>Yes. Choose text mode or the Beyond Presence video avatar mode when it is configured and available.</p></details>
              <details><summary>What feedback will I receive?</summary><p>Text interviews receive a practice score, category feedback, answer-level strengths and improvements, and one project idea.</p></details>
              <details><summary>Do I need previous interview experience?</summary><p>No. The application is suitable for beginners and experienced candidates preparing for a specific role.</p></details>
              <details><summary>How can I start an interview?</summary><p>Use any Start Interview or Dashboard button, enter your details, and upload a PDF resume.</p></details>
            </div>
          </div>
        </section>

        <section class="cta-section">
          <div class="container cta-inner">
            <div><div class="eyebrow light">Start preparing</div><h2>Your Next Interview Could Be Your Best One.</h2><p>Take five minutes to understand your strengths, improve your answers, and prepare for your next opportunity.</p></div>
            <a class="button button-white button-large" href="{dashboard_url}" target="_top">Go to Dashboard</a>
          </div>
        </section>
      </main>

      <footer>
        <div class="container footer-grid">
          <div><a class="brand footer-brand" href="?view=landing" target="_top">{_logo()}</a><p>A resume-aware mock interview experience for focused, practical preparation.</p></div>
          <nav aria-label="Footer navigation"><strong>Explore</strong><a href="#how-it-works">How It Works</a><a href="#features">Features</a><a href="#faq">FAQ</a></nav>
          <div class="footer-copyright"><strong>AI Interviewer</strong><p>&copy; 2026 AI Interviewer</p></div>
        </div>
      </footer>
    </div>
    """
    html = "\n".join(line for line in dedent(html).splitlines() if line.strip())
    st.markdown(html, unsafe_allow_html=True)
