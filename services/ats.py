from services.nlp import extract_skills

def extract_skills_from_job_description(jd_text: str) -> list:
    return extract_skills(jd_text)

def calculate_ats_score(doc_skills: list, jd_skills: list) -> dict:
    if not jd_skills:
        return {"score": 0, "missing": jd_skills}
    matched = [s for s in jd_skills if s in doc_skills]
    missing = [s for s in jd_skills if s not in doc_skills]
    score = int((len(matched) / len(jd_skills)) * 100)
    return {"score": score, "missing": missing}
