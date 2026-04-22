import re
from PyPDF2 import PdfReader

SKILLS_LIST = [
    "Python", "SQL", "Machine Learning", "Data Analysis", "TensorFlow",
    "PyTorch", "Pandas", "NumPy", "Java", "C++", "Communication",
    "Project Management", "Deep Learning", "AWS", "Docker", "Kubernetes"
]

def extract_text_from_pdf(file_path: str) -> str:
    try:
        reader = PdfReader(file_path)
        return "\n".join([p.extract_text() or "" for p in reader.pages])
    except Exception as e:
        print(f"❌ Error reading PDF: {e}")
        return ""

def extract_skills(text: str) -> list:
    found = []
    for skill in SKILLS_LIST:
        if re.search(r"\b" + re.escape(skill) + r"\b", text, flags=re.IGNORECASE):
            found.append(skill)
    return found
