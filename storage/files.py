import os
from datetime import datetime
from db import get_session
from models import Document, DocType, Application
from services.nlp import extract_text_from_pdf, extract_skills
from services.ats import extract_skills_from_job_description, calculate_ats_score
from sqlmodel import select

BASE_UPLOAD_DIR = "uploads"


def ensure_directories():
    # ... (this function is unchanged)
    subfolders = ["resumes", "cover_letters", "portfolios"]
    for folder in subfolders:
        os.makedirs(os.path.join(BASE_UPLOAD_DIR, folder), exist_ok=True)


def save_document(application_id: int, category: str, uploaded_file, doc_style: str) -> str:
    # ... (this function is unchanged)
    ensure_directories()
    if category not in ["resumes", "cover_letters", "portfolios"]:
        raise ValueError(f"Invalid category: {category}")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_name = uploaded_file.name.replace(" ", "_")
    upload_dir = os.path.join(BASE_UPLOAD_DIR, category)
    file_path = os.path.join(upload_dir, f"{timestamp}_{safe_name}")
    with open(file_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    category_to_doctype = {"resumes": DocType.resume, "cover_letters": DocType.cover_letter,
                           "portfolios": DocType.portfolio}
    doc_type = category_to_doctype[category]
    skills_str = None
    if file_path.lower().endswith(".pdf"):
        text = extract_text_from_pdf(file_path)
        skills = extract_skills(text)
        if skills:
            skills_str = ", ".join(sorted(list(set(skills))))
    with get_session() as session:
        new_doc = Document(application_id=application_id, type=doc_type, file_path=file_path,
                           skills_extracted=skills_str, style=doc_style)
        session.add(new_doc)
        session.commit()
        session.refresh(new_doc)
        app_obj = session.get(Application, application_id)
        if app_obj and app_obj.job_description:
            jd_skills = extract_skills_from_job_description(app_obj.job_description)
            docs_for_app = session.exec(select(Document).where(Document.application_id == application_id)).all()
            doc_skills = []
            for d in docs_for_app:
                if d.skills_extracted:
                    doc_skills.extend([s.strip() for s in d.skills_extracted.split(",")])
            unique_doc_skills = sorted(list(set(doc_skills)))
            result = calculate_ats_score(unique_doc_skills, jd_skills)
            app_obj.ats_score = result["score"]
            session.add(app_obj)
            session.commit()
    return file_path


# --- NEW FUNCTION TO ADD ---
def delete_document_file(doc_id: int):
    """
    Deletes a document record from the database and its physical file.
    """
    with get_session() as session:
        # Find the document by its ID
        doc_to_delete = session.get(Document, doc_id)
        if doc_to_delete:
            file_path = doc_to_delete.file_path

            # 1. Delete the record from the database
            session.delete(doc_to_delete)
            session.commit()

            # 2. Delete the actual file from the 'uploads' folder
            try:
                if os.path.exists(file_path):
                    os.remove(file_path)
                    print(f"Successfully deleted file: {file_path}")
                return True
            except OSError as e:
                print(f"Error deleting file {file_path}: {e}")
                return False
    return False

