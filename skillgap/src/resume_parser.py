"""
resume_parser.py  (v2 — CareerAI)
------------------------------------
Extracts a student profile (name, skills, projects, experience) from an
uploaded resume PDF or DOCX file.

NEW in v2:
  • DOCX support via python-docx
  • spaCy NER for smarter name extraction (falls back to heuristic)
  • Accepts plain file path strings (from FastAPI) OR file-like objects
    (from Streamlit) — both work transparently.

Install:
    pip install pdfplumber python-docx spacy
    python -m spacy download en_core_web_sm
"""

import os
import re
from pathlib import Path
import pdfplumber
import pandas as pd

# ── Optional: python-docx for DOCX parsing ────────────────────────────────────
try:
    from docx import Document as DocxDocument
    _DOCX_AVAILABLE = True
except ImportError:
    _DOCX_AVAILABLE = False

# ── Optional: spaCy for smarter NER extraction ──────────────────────────
try:
    import spacy
    _nlp = spacy.load("en_core_web_sm")
    _SPACY_AVAILABLE = True
except (ImportError, OSError):
    _nlp = None
    _SPACY_AVAILABLE = False

_SPACY_RULER_INITIALIZED = False

EDUCATION_TERMS = [
    "b.tech", "btech", "m.tech", "mtech", "b.e", "m.e", "bca", "mca",
    "b.sc", "m.sc", "bachelor of technology", "master of technology",
    "bachelor of engineering", "computer science", "data science",
    "information technology", "artificial intelligence", "electronics"
]

def _setup_spacy_ner(skill_vocab: set):
    """Initializes spaCy EntityRuler for custom SKILL and EDUCATION recognition."""
    global _nlp, _SPACY_RULER_INITIALIZED
    if not _SPACY_AVAILABLE or _nlp is None or _SPACY_RULER_INITIALIZED:
        return

    try:
        if "career_entity_ruler" not in _nlp.pipe_names:
            ruler = _nlp.add_pipe("entity_ruler", name="career_entity_ruler", before="ner")
            patterns = []
            for skill in skill_vocab:
                words = skill.strip().split()
                if words:
                    patterns.append({"label": "SKILL", "pattern": [{"LOWER": w.lower()} for w in words]})
            for edu in EDUCATION_TERMS:
                words = edu.strip().split()
                if words:
                    patterns.append({"label": "EDUCATION", "pattern": [{"LOWER": w.lower()} for w in words]})
            ruler.add_patterns(patterns)
        _SPACY_RULER_INITIALIZED = True
    except Exception as e:
        print(f"[spaCy NER] Warning during EntityRuler setup: {e}")

from ocr_engine import extract_text_via_pdf_ocr, extract_text_from_image, is_ocr_available

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(SCRIPT_DIR, "..", "data")


# ── Text extraction helpers ────────────────────────────────────────────────────

def _extract_text_from_pdf(source) -> str:
    """Accepts a file path string OR a file-like object (Streamlit UploadedFile)."""
    parts = []
    with pdfplumber.open(source) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                parts.append(text)
    extracted = "\n".join(parts)

    # Scanned PDF fallback: if text count is extremely low (<40 chars), invoke Tesseract OCR
    if len(extracted.strip()) < 40 and isinstance(source, (str, Path)):
        print("[ResumeParser] Low text count detected. Triggering Tesseract OCR fallback for scanned PDF...")
        ocr_text = extract_text_via_pdf_ocr(str(source))
        if ocr_text.strip():
            return ocr_text

    return extracted


def _extract_text_from_docx(file_path: str) -> str:
    if not _DOCX_AVAILABLE:
        return ""
    doc = DocxDocument(file_path)
    return "\n".join(para.text for para in doc.paragraphs)


def _extract_text(source) -> str:
    """Route to the right extractor based on file type."""
    # File-like objects (Streamlit) → assume PDF
    if hasattr(source, "read"):
        return _extract_text_from_pdf(source)

    path = Path(str(source))
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return _extract_text_from_pdf(source)
    elif suffix in {".docx", ".doc"}:
        return _extract_text_from_docx(str(source))
    elif suffix in {".png", ".jpg", ".jpeg"}:
        return extract_text_from_image(str(source))
    # Unknown format — try pdfplumber anyway
    return _extract_text_from_pdf(source)



# ── Core extraction functions ──────────────────────────────────────────────────

def build_skill_vocabulary(roles_df: pd.DataFrame) -> set:
    """Flatten every required + preferred skill across all roles into one lowercase set."""
    vocab = set()
    for _, row in roles_df.iterrows():
        for col in ["required_skills", "preferred_skills"]:
            val = row.get(col)
            if pd.notna(val) and val:
                for skill in str(val).split(","):
                    s = skill.strip().lower()
                    if s:
                        vocab.add(s)
    return vocab


def extract_text_from_pdf(pdf_path_or_file) -> str:
    """Backward-compatible wrapper (kept for Streamlit dashboard)."""
    return _extract_text(pdf_path_or_file)


def extract_name(text: str) -> str:
    """
    Use spaCy PERSON NER if available; otherwise fall back to heuristic
    (first short non-numeric line in the resume).
    """
    if _SPACY_AVAILABLE and _nlp:
        doc = _nlp(text[:500])  # only scan the top of the resume
        for ent in doc.ents:
            if ent.label_ == "PERSON" and len(ent.text.split()) >= 2:
                return ent.text.strip()
    # Heuristic fallback
    for line in text.splitlines():
        line = line.strip()
        if line and len(line.split()) <= 5 and not any(ch.isdigit() for ch in line):
            return line
    return "Unknown"


def extract_skills(text: str, skill_vocab: set) -> list:
    """Match skill vocabulary terms against the resume text (word-boundary aware)."""
    text_lower = text.lower()
    found = []
    for skill in skill_vocab:
        # word-boundary match so 'ai' doesn't match inside 'air' or 'said'
        pattern = r"(?<![a-z0-9])" + re.escape(skill) + r"(?![a-z0-9])"
        if re.search(pattern, text_lower):
            found.append(skill.title())
    return sorted(set(found))


def extract_projects(text: str) -> str:
    """Grab text under a 'PROJECTS' heading up to the next all-caps section heading."""
    lines = text.splitlines()
    capture = False
    project_lines = []
    for line in lines:
        stripped = line.strip()
        if re.match(r"^(projects?|academic projects?)\s*$", stripped, re.IGNORECASE):
            capture = True
            continue
        if capture:
            # stop at the next section heading (all-caps line, common in resumes)
            if stripped.isupper() and len(stripped) > 3 and stripped != stripped.lower():
                break
            if stripped:
                project_lines.append(stripped)
    return " | ".join(project_lines[:6]) if project_lines else "Not found"


INTERNSHIP_TERMS = {
    "intern", "internship", "internships", "trainee", "traineeship",
    "apprentice", "apprenticeship", "fellow", "fellowship",
    "summer intern", "winter intern", "research intern", "student"
}

ACADEMIC_TERMS = {
    "b.tech", "btech", "m.tech", "mtech", "b.e", "m.e", "bca", "mca",
    "b.sc", "bsc", "m.sc", "msc", "bachelor", "master", "phd", "doctorate",
    "degree", "university", "college", "institute", "school", "intermediate",
    "high school", "cbse", "icse", "cgpa", "gpa", "percentage", "curriculum",
    "course", "coursework"
}


def extract_experience_years(text: str) -> float:
    """
    Extracts full-time professional work experience years.
    CRITICAL DISTINCTIONS:
      • Internships, trainee positions, and student projects are NOT counted
        as full-time work experience (they yield 0.0 yrs / Fresher status).
      • Date ranges under 'EDUCATION' or containing degree/college references
        (e.g. 2021-2024 for B.Tech) are strictly excluded.
      • Only genuine full-time positions (e.g. Engineer, Developer, Analyst)
        under a Work Experience / Employment section are counted.
    """
    # 1. Check explicit professional experience phrases (e.g., '3+ years of professional experience')
    explicit_matches = re.finditer(
        r"(\d+(?:\.\d+)?)\s*\+?\s*years?\s+(?:of\s+)?(?:full[- ]?time\s+|work\s+|professional\s+|industry\s+|relevant\s+)?experience",
        text,
        re.IGNORECASE,
    )
    for m in explicit_matches:
        start = max(0, m.start() - 80)
        end = min(len(text), m.end() + 80)
        surrounding = text[start:end].lower()
        if any(term in surrounding for term in ACADEMIC_TERMS):
            continue
        if any(term in surrounding for term in INTERNSHIP_TERMS):
            continue
        return float(m.group(1))

    # 2. Section-based date range parsing
    lines = text.splitlines()
    in_work_exp = False
    total_years = 0.0

    section_headings = {
        "education": re.compile(r"^\s*(?:education|academics?|qualifications?|academic\s+background)[:\s]*$", re.I),
        "internships": re.compile(r"^\s*(?:internships?|internship\s+experience|industrial\s+training|trainings?)[:\s]*$", re.I),
        "work_exp": re.compile(r"^\s*(?:work\s+experience|professional\s+experience|employment(?:\s+history)?|work\s+history|experience)[:\s]*$", re.I),
        "other": re.compile(r"^\s*(?:projects?|academic\s+projects?|personal\s+projects?|skills?|technical\s+skills?|certifications?|achievements?|publications?|leadership|activities)[:\s]*$", re.I),
    }

    current_role_is_intern = False

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue

        # Section transition check
        if section_headings["work_exp"].match(stripped):
            in_work_exp = True
            current_role_is_intern = False
            continue
        elif (
            section_headings["education"].match(stripped)
            or section_headings["internships"].match(stripped)
            or section_headings["other"].match(stripped)
        ):
            in_work_exp = False
            continue

        if in_work_exp:
            line_lower = stripped.lower()
            # If line mentions intern/trainee/student, mark this sub-block as internship (do not count as exp)
            if any(term in line_lower for term in INTERNSHIP_TERMS):
                current_role_is_intern = True
            elif re.search(r"\b(engineer|developer|architect|lead|analyst|manager|consultant|specialist|officer|associate)\b", line_lower):
                if not any(term in line_lower for term in INTERNSHIP_TERMS):
                    current_role_is_intern = False

            if not current_role_is_intern:
                # Discard academic mentions on the same line
                if any(term in line_lower for term in ACADEMIC_TERMS):
                    continue

                date_match = re.search(
                    r"(?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s*)?(20\d{2})\s*[-–—to]+\s*(?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s*)?(20\d{2}|present)",
                    stripped,
                    re.I,
                )
                if date_match:
                    s_yr = int(date_match.group(1))
                    e_raw = date_match.group(2).lower()
                    e_yr = 2026 if e_raw == "present" else int(e_raw)
                    diff = max(0, e_yr - s_yr)
                    if 0 < diff <= 30:
                        total_years += diff

    return round(total_years, 1)


def extract_entities_with_spacy(text: str, skill_vocab: set) -> dict:
    """
    Full spaCy NER extraction: extracts SKILL, EDUCATION, ORG, and PERSON entities.
    """
    _setup_spacy_ner(skill_vocab)
    if not _SPACY_AVAILABLE or _nlp is None:
        return {
            "name": extract_name(text),
            "skills": extract_skills(text, skill_vocab),
            "education": [],
            "organizations": [],
        }

    doc = _nlp(text[:4000])  # process first 4000 characters
    skills = set()
    education = set()
    orgs = set()
    name = "Unknown"

    for ent in doc.ents:
        if ent.label_ == "SKILL":
            skills.add(ent.text.strip().title())
        elif ent.label_ == "EDUCATION":
            education.add(ent.text.strip().title())
        elif ent.label_ == "ORG" and len(ent.text.strip()) > 2:
            orgs.add(ent.text.strip())
        elif ent.label_ == "PERSON" and name == "Unknown" and len(ent.text.split()) >= 2:
            name = ent.text.strip()

    # Fallback if name wasn't detected by NER
    if name == "Unknown":
        name = extract_name(text)

    # Combine with regex word-boundary skill extractor for completeness
    regex_skills = set(extract_skills(text, skill_vocab))
    combined_skills = sorted(skills | regex_skills)

    return {
        "name": name,
        "skills": combined_skills,
        "education": sorted(education),
        "organizations": sorted(list(orgs)[:5]),
    }


def parse_resume_to_student_profile(pdf_path_or_file, student_id: str, roles_df: pd.DataFrame) -> dict:
    """
    Full pipeline: PDF or DOCX → student profile dict.
    Accepts a file path string (FastAPI) or file-like object (Streamlit).
    Uses full spaCy custom NER for entity recognition.
    """
    text = _extract_text(pdf_path_or_file)
    vocab = build_skill_vocabulary(roles_df)
    entities = extract_entities_with_spacy(text, vocab)

    return {
        "student_id": student_id,
        "student_name": entities["name"],
        "skills": ", ".join(entities["skills"]),
        "spacy_skills": entities["skills"],
        "spacy_education": entities["education"],
        "spacy_organizations": entities["organizations"],
        "projects": extract_projects(text),
        "domain_interest": "Not specified",
        "experience_years": extract_experience_years(text),
    }


if __name__ == "__main__":
    # quick manual test: point this at a real resume PDF path to sanity check
    import sys
    if len(sys.argv) < 2:
        print("Usage: python resume_parser.py path/to/resume.pdf")
        sys.exit(0)

    roles = pd.read_csv(os.path.join(DATA_DIR, "industry_roles.csv"))
    profile = parse_resume_to_student_profile(sys.argv[1], "TEST01", roles)
    for k, v in profile.items():
        print(f"{k}: {v}")