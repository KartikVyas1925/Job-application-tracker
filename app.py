import os
from datetime import date
import streamlit as st
from sqlmodel import select
import plotly.graph_objects as go

from storage.files import save_document, delete_document_file
from db import init_db, get_session
from models import Application, Document, DocType, Interview, AppStatus
from services.ats import extract_skills_from_job_description, calculate_ats_score


# --- NEW: Advanced CSS for Kanban board and interactive elements ---
def load_css():
    st.markdown("""
        <style>
            .stApp {
                background-color: #0d1117;
                color: #c9d1d9;
            }
            [data-testid="stSidebar"] {
                background-color: #161b22;
            }
            .kanban-column {
                background-color: #161b22;
                border-radius: 10px;
                padding: 15px;
                margin: 5px;
                border: 1px solid #30363d;
            }
            .kanban-header {
                font-size: 1.2rem;
                font-weight: bold;
                padding-bottom: 10px;
                border-bottom: 2px solid #30363d;
                margin-bottom: 15px;
                color: #8b949e;
            }
            .kanban-card {
                background-color: #0d1117;
                border: 1px solid #30363d;
                border-radius: 8px;
                padding: 15px;
                margin-bottom: 10px;
                transition: transform 0.2s, box-shadow 0.2s;
            }
            .kanban-card:hover {
                transform: translateY(-5px);
                box-shadow: 0 8px 30px rgba(0, 0, 0, 0.4);
                border-color: #8b949e;
            }
            .status-tag {
                display: inline-block;
                padding: 4px 10px;
                border-radius: 15px;
                font-size: 0.8rem;
                font-weight: bold;
                margin-top: 10px;
            }
            .status-Submitted { background-color: #213047; color: #58a6ff; }
            .status-Interviewing { background-color: #342921; color: #f0883e; }
            .status-Offer { background-color: #1c3325; color: #56d364; }
            .status-Rejected { background-color: #3b2024; color: #ff7b72; }
        </style>
    """, unsafe_allow_html=True)


# --- NEW: Helper function for the ATS Score Gauge Chart ---
def create_gauge_chart(score):
    if score is None: score = 0
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=score,
        domain={'x': [0, 1], 'y': [0, 1]},
        title={'text': "ATS Match Score", 'font': {'size': 24, 'color': '#c9d1d9'}},
        gauge={
            'axis': {'range': [None, 100], 'tickwidth': 1, 'tickcolor': "#c9d1d9"},
            'bar': {'color': "#58a6ff"},
            'bgcolor': "#161b22",
            'borderwidth': 2,
            'bordercolor': "#30363d",
            'steps': [
                {'range': [0, 50], 'color': '#3b2024'},
                {'range': [50, 80], 'color': '#342921'},
                {'range': [80, 100], 'color': '#1c3325'}],
        }))
    fig.update_layout(paper_bgcolor="#0d1117", font={'color': '#c9d1d9'})
    return fig


# --- NEW: Helper function for the visual progress tracker ---
def display_progress_bar(status: AppStatus):
    stages = ["Submitted", "Interviewing", "Offer"]
    current_stage_index = stages.index(status.value) if status.value in stages else -1

    cols = st.columns(len(stages))
    for i, stage in enumerate(stages):
        with cols[i]:
            if i <= current_stage_index:
                st.success(f"✓ {stage}")
            else:
                st.info(f"⏳ {stage}")


st.set_page_config(page_title="Smart Job Applications", layout="wide", page_icon="🚀")
load_css()
init_db()

# --- Navigation Setup ---
st.sidebar.title("📂 Navigation")
# ... (Navigation logic is the same)
nav_options = ["Applications", "Documents Manager"]
if 'page' not in st.session_state: st.session_state.page = "Applications"


def update_page_navigation(): st.session_state.page = st.session_state._page_selector


try:
    current_index = nav_options.index(st.session_state.page)
except ValueError:
    current_index = 0
st.sidebar.radio("Go to", nav_options, index=current_index, on_change=update_page_navigation, key='_page_selector')
page = st.session_state.page

# =========================
#      Applications Page (Kanban View)
# =========================
if page == "Applications":
    st.title("🚀 My Job Application Pipeline")

    with st.expander("➕ Add New Application"):
        with st.form("new_app_form_modal"):
            notes = st.text_input("Company Name or Role")
            if st.form_submit_button("Create Application"):
                with get_session() as session:
                    new_app = Application(notes=notes or "")
                    session.add(new_app)
                    session.commit()
                st.success("Application added!")
                st.rerun()

    with get_session() as session:
        apps = session.exec(select(Application)).all()

    # --- NEW: Logic to sort apps into Kanban columns ---
    submitted = [app for app in apps if app.status == AppStatus.submitted]
    interviewing = [app for app in apps if app.status == AppStatus.interviewing]
    offer = [app for app in apps if app.status == AppStatus.offer]
    rejected = [app for app in apps if app.status == AppStatus.rejected]

    col1, col2, col3, col4 = st.columns(4)

    # Submitted Column
    with col1:
        st.markdown('<div class="kanban-column"><div class="kanban-header">📝 Submitted</div></div>',
                    unsafe_allow_html=True)
        for app in submitted:
            with st.container():
                st.markdown(f'<div class="kanban-card"><h5>{app.notes}</h5>', unsafe_allow_html=True)
                st.metric("ATS Score", f"{app.ats_score or 0}%")
                if st.button("Manage", key=f"manage_{app.id}"):
                    st.session_state.selected_app_id = app.id
                    st.session_state.page = "Documents Manager"
                    st.rerun()
                st.markdown('</div>', unsafe_allow_html=True)

    # Interviewing Column
    with col2:
        st.markdown('<div class="kanban-column"><div class="kanban-header">🤝 Interviewing</div></div>',
                    unsafe_allow_html=True)
        for app in interviewing:
            with st.container():
                st.markdown(f'<div class="kanban-card"><h5>{app.notes}</h5>', unsafe_allow_html=True)
                st.metric("ATS Score", f"{app.ats_score or 0}%")
                if st.button("Manage", key=f"manage_{app.id}"):
                    st.session_state.selected_app_id = app.id
                    st.session_state.page = "Documents Manager"
                    st.rerun()
                st.markdown('</div>', unsafe_allow_html=True)

    # Offer Column
    with col3:
        st.markdown('<div class="kanban-column"><div class="kanban-header">🏆 Offer</div></div>', unsafe_allow_html=True)
        for app in offer:
            with st.container():
                st.markdown(f'<div class="kanban-card"><h5>{app.notes}</h5>', unsafe_allow_html=True)
                st.metric("ATS Score", f"{app.ats_score or 0}%")
                if st.button("Manage", key=f"manage_{app.id}"):
                    st.session_state.selected_app_id = app.id
                    st.session_state.page = "Documents Manager"
                    st.rerun()
                st.markdown('</div>', unsafe_allow_html=True)

    # Rejected Column
    with col4:
        st.markdown('<div class="kanban-column"><div class="kanban-header">❌ Rejected</div></div>',
                    unsafe_allow_html=True)
        for app in rejected:
            with st.container():
                st.markdown(f'<div class="kanban-card"><h5>{app.notes}</h5>', unsafe_allow_html=True)
                if st.button("Manage", key=f"manage_{app.id}"):
                    st.session_state.selected_app_id = app.id
                    st.session_state.page = "Documents Manager"
                    st.rerun()
                st.markdown('</div>', unsafe_allow_html=True)


# =========================
#   Documents Manager Page
# =========================
elif page == "Documents Manager":
    # ... (Logic to get selected app is the same)
    with get_session() as session:
        apps = session.exec(select(Application)).all()
    app_ids_and_notes = {a.id: a.notes for a in apps}
    if not app_ids_and_notes: st.stop()
    sel_id = st.session_state.get("selected_app_id")
    if sel_id not in app_ids_and_notes:
        st.session_state.page = "Applications"
        st.rerun()
    else:
        default_index = list(app_ids_and_notes.keys()).index(sel_id)

    app_obj = session.get(Application, sel_id)

    st.title(f"Managing: {app_obj.notes}")

    # --- NEW: Visual Progress Tracker ---
    display_progress_bar(app_obj.status)
    st.markdown("---")

    tab_overview, tab_docs, tab_interviews, tab_ats = st.tabs(
        ["📌 Overview", "📑 Documents", "🤝 Interviews", "📊 ATS Score"])

    with tab_overview:
        c1, c2 = st.columns([2, 1])
        with c1:
            st.subheader("📝 Job Description")
            jd_text = st.text_area("Paste Job Description Here", value=app_obj.job_description or "", height=300)
            if st.button("💾 Save JD"):
                app_obj.job_description = jd_text
                session.add(app_obj)
                session.commit()
                st.success("Job description saved.")
                st.rerun()
        with c2:
            st.subheader("Application Status")
            status_options = [s.value for s in AppStatus]
            current_status_index = status_options.index(app_obj.status.value)
            new_status_str = st.selectbox("Update Status", options=status_options, index=current_status_index)
            if st.button("Save Status"):
                app_obj.status = AppStatus(new_status_str)
                session.add(app_obj)
                session.commit()
                st.success(f"Status updated to '{new_status_str}'!")
                st.rerun()

            # --- NEW: Delete button is now here for clarity ---
            st.subheader("Delete Application")
            if st.button("❌ Delete this Application Permanently", type="primary"):
                with get_session() as session:
                    docs_to_delete = session.exec(select(Document).where(Document.application_id == app_obj.id)).all()
                    for doc in docs_to_delete: delete_document_file(doc.id)
                    app_to_delete = session.get(Application, app_obj.id)
                    session.delete(app_to_delete)
                    session.commit()
                st.success(f"Application '{app_obj.notes}' was deleted.")
                st.session_state.page = "Applications"
                st.rerun()

    with tab_docs:
        # ... (Upload and list logic is largely the same, but with containers for cards)
        st.subheader("📤 Upload New Document")


        def on_file_upload():
            st.session_state.file_processed = False


        category = st.selectbox("Category", ["resumes", "cover_letters", "portfolios"])
        doc_style = st.text_input("Document Style", help="Tag your resume/CV style for future insights.")
        uploaded_file = st.file_uploader("Upload File", type=["pdf", "docx"], key="file_uploader",
                                         on_change=on_file_upload)
        if uploaded_file and not st.session_state.get("file_processed", False):
            save_document(sel_id, category, uploaded_file, doc_style)
            st.session_state.file_processed = True
            st.success("Document uploaded!")
            st.rerun()

        st.subheader("🗂️ Existing Documents")
        docs = session.exec(select(Document).where(Document.application_id == sel_id)).all()
        if not docs:
            st.info("No documents uploaded yet.")
        else:
            for doc in docs:
                with st.container(border=True):
                    doc_c1, doc_c2 = st.columns([5, 1])
                    with doc_c1:
                        name = os.path.basename(doc.file_path)
                        st.write(f"**{doc.type.value.replace('_', ' ').title()}**: {name}")
                        if doc.style: st.caption(f"Style: {doc.style}")
                        if doc.skills_extracted: st.caption(f"Skills: {doc.skills_extracted}")
                    with doc_c2:
                        if st.button("❌ Delete", key=f"delete_doc_{doc.id}"):
                            if delete_document_file(doc.id):
                                st.success("Document deleted.")
                                st.rerun()

    with tab_interviews:
        # ... (Interview logic is the same)
        st.header("🤝 Interviews")
        with st.form("new_interview_form", clear_on_submit=True):
            st.subheader("➕ Log New Interview")
            interview_stage = st.text_input("Interview Stage")
            interview_date = st.date_input("Date", value=date.today())
            interview_feedback = st.text_area("Feedback & Notes")
            if st.form_submit_button("Save Interview Log") and interview_stage:
                new_interview = Interview(application_id=sel_id, stage=interview_stage, interview_date=interview_date,
                                          feedback=interview_feedback)
                session.add(new_interview)
                session.commit()
                st.success("Interview log saved!")
                st.rerun()
        st.subheader("🗓️ Logged Interviews")
        interviews = session.exec(select(Interview).where(Interview.application_id == sel_id)).all()
        if not interviews:
            st.info("No interviews logged yet.")
        else:
            for iv in sorted(interviews, key=lambda i: i.interview_date, reverse=True):
                with st.expander(f"**{iv.stage}** on {iv.interview_date.strftime('%B %d, %Y')}"):
                    st.write(iv.feedback or "_No feedback notes._")

    with tab_ats:
        st.header("📊 ATS Score Analysis")
        # --- NEW: Using the interactive gauge chart ---
        st.plotly_chart(create_gauge_chart(app_obj.ats_score), use_container_width=True)

        if st.button("📊 Recalculate ATS Score"):
            jd_skills = extract_skills_from_job_description(app_obj.job_description)
            docs = session.exec(select(Document).where(Document.application_id == sel_id)).all()
            doc_skills = [s.strip() for d in docs if d.skills_extracted for s in d.skills_extracted.split(",")]
            result = calculate_ats_score(sorted(list(set(doc_skills))), jd_skills)
            app_obj.ats_score = result["score"]
            session.add(app_obj)
            session.commit()
            st.rerun()

        # ... (Missing skills logic remains)
        if app_obj.job_description:
            jd_skills = extract_skills_from_job_description(app_obj.job_description)
            docs = session.exec(select(Document).where(Document.application_id == sel_id)).all()
            doc_skills = [s.strip() for d in docs if d.skills_extracted for s in d.skills_extracted.split(",")]
            result = calculate_ats_score(sorted(list(set(doc_skills))), jd_skills)
            if result["missing"]:
                st.warning(f"**Missing Skills:** {', '.join(result['missing'])}")
            else:
                st.success("All JD skills are covered in your documents!")

