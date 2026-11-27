# skillgap/src/ats_checker.py
"""
ATS (Applicant Tracking System) Compatibility Engine — CareerAI
-----------------------------------------------------------------
Comprehensive diagnostic inspection for resumes:
    1. Contact Information Verification (Email, Phone, Portfolio links)
    2. Standard Section Architecture (Education, Skills, Projects, Experience)
    3. Font Hygiene & Typography Analysis (Font families, Font consistency, Size range)
    4. Table & Layout Risk Detection (Multi-column / table detection)
    5. Technical Keyword Density & Length Optimization
"""

import re
from pathlib import Path
from typing import Dict, Any, List, Set

import pdfplumber

try:
    from docx import Document as DocxDocument
    _DOCX_AVAILABLE = True
except ImportError:
    _DOCX_AVAILABLE = False


# ── Regex patterns ────────────────────────────────────────────────────────────
EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")
PHONE_RE = re.compile(r"(\+91[\-\s]?)?[6-9]\d{9}")
LINKEDIN_RE = re.compile(r"linkedin\.com/in/[a-zA-Z0-9._\-]+", re.I)
GITHUB_RE = re.compile(r"github\.com/[a-zA-Z0-9._\-]+", re.I)

SECTION_PATTERNS = {
    "education":   re.compile(r"\b(education|academic|qualification|degree|university)\b", re.I),
    "skills":      re.compile(r"\b(skills|technical skills|core competencies|technologies|tools)\b", re.I),
    "projects":    re.compile(r"\b(projects?|academic projects?|personal projects?|work portfolio)\b", re.I),
    "experience":  re.compile(r"\b(experience|work experience|internship|employment|professional background)\b", re.I),
}

TECHNICAL_KEYWORDS = {
    "python", "java", "sql", "javascript", "react", "node", "django",
    "machine learning", "deep learning", "tensorflow", "pytorch", "aws",
    "docker", "kubernetes", "git", "linux", "api", "rest", "flask",
    "fastapi", "pandas", "numpy", "scikit", "data", "analytics",
    "cloud", "devops", "agile", "html", "css", "typescript", "c++",
    "c#", "golang", "microservices", "ci/cd", "mongodb", "postgresql",
}

ATS_SAFE_FONT_FAMILIES = {
    "arial", "calibri", "times", "timesnewroman", "helvetica",
    "georgia", "verdana", "garamond", "tahoma", "cambria", "roboto"
}

IDEAL_WORD_COUNT = (300, 1000)


def _clean_font_name(raw_name: str) -> str:
    """Cleans embedded PDF font names like 'BCDFEE+Calibri-Bold' -> 'Calibri'."""
    if not raw_name:
        return "Unknown"
    name = raw_name.split("+")[-1]  # remove subset prefix
    name = name.split("-")[0].split(",")[0]  # remove weight suffixes
    return name.strip()


def _analyze_pdf_fonts(pdf_path: str) -> Dict[str, Any]:
    """Inspects font hygiene, size range, and layout structures in a PDF."""
    detected_fonts: Set[str] = set()
    font_sizes: List[float] = []
    has_tables = False
    total_tables_count = 0

    try:
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                # 1. Analyze characters and fonts
                chars = page.chars
                for ch in chars:
                    fname = ch.get("fontname")
                    if fname:
                        detected_fonts.add(_clean_font_name(fname))
                    size = ch.get("size")
                    if size and size > 0:
                        font_sizes.append(float(size))

                # 2. Check for tables that might break ATS parsers
                tables = page.extract_tables()
                if tables:
                    has_tables = True
                    total_tables_count += len(tables)
    except Exception as e:
        print(f"[ATS Font Check] Error reading fonts: {e}")

    font_list = sorted(list(detected_fonts))
    font_count = len(font_list)
    is_consistent = (font_count <= 3)

    # Check for ATS-safe standard fonts
    has_safe_font = any(
        any(safe in f.lower() for safe in ATS_SAFE_FONT_FAMILIES) for f in font_list
    ) if font_list else True

    min_size = round(min(font_sizes), 1) if font_sizes else 10.0
    max_size = round(max(font_sizes), 1) if font_sizes else 16.0
    avg_size = round(sum(font_sizes) / len(font_sizes), 1) if font_sizes else 11.0

    size_warning = None
    if min_size < 8.0:
        size_warning = f"Very small text detected ({min_size}pt). Text below 8.5pt is often dropped by ATS parsers."

    return {
        "fonts_detected": font_list if font_list else ["Standard Digital Font"],
        "font_count": font_count if font_count > 0 else 1,
        "is_font_consistent": is_consistent,
        "has_ats_safe_font": has_safe_font,
        "min_size": min_size,
        "max_size": max_size,
        "avg_size": avg_size,
        "size_warning": size_warning,
        "has_tables": has_tables,
        "table_count": total_tables_count,
    }


def _extract_text(file_path: str) -> str:
    path = Path(file_path)
    suffix = path.suffix.lower()

    if suffix == ".pdf":
        parts = []
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    parts.append(text)
        return "\n".join(parts)

    elif suffix in {".docx", ".doc"} and _DOCX_AVAILABLE:
        doc = DocxDocument(file_path)
        return "\n".join(para.text for para in doc.paragraphs)

    elif suffix == ".txt":
        try:
            return path.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            return ""

    return ""


def _keyword_density(text: str) -> float:
    words = re.findall(r"\b\w+\b", text.lower())
    if not words:
        return 0.0
    hits = sum(1 for w in words if w in TECHNICAL_KEYWORDS)
    return round((hits / len(words)) * 100, 2)


def check_ats_compatibility(
    file_path: str,
    target_role: str = "Software Engineer",
    lang: str = "en"
) -> Dict[str, Any]:
    """
    Comprehensive ATS Inspection:
    Evaluates Content Architecture, Font Hygiene, Layout Risks, and Keyword Saturation,
    augmented by LLM-powered deep ATS diagnostic and STAR/XYZ bullet rewrites.
    """
    text = _extract_text(file_path)
    path = Path(file_path)
    is_pdf = path.suffix.lower() == ".pdf"

    if not text.strip():
        return {
            "ats_score": 0,
            "has_email": False,
            "has_phone": False,
            "has_education": False,
            "has_skills": False,
            "has_projects": False,
            "has_experience": False,
            "keyword_density": 0.0,
            "font_hygiene_score": 0,
            "content_score": 0,
            "font_details": {},
            "suggestions": [
                "Could not extract digital text from resume. "
                "Ensure the document is a clean PDF/DOCX and not a flattened image."
            ],
        }

    # ── 1. Content & Section Verification ─────────────────────────
    has_email = bool(EMAIL_RE.search(text))
    has_phone = bool(PHONE_RE.search(text))
    has_linkedin = bool(LINKEDIN_RE.search(text))
    has_github = bool(GITHUB_RE.search(text))

    has_education = bool(SECTION_PATTERNS["education"].search(text))
    has_skills = bool(SECTION_PATTERNS["skills"].search(text))
    has_projects = bool(SECTION_PATTERNS["projects"].search(text))
    has_experience = bool(SECTION_PATTERNS["experience"].search(text))

    content_score = 0
    if has_email: content_score += 15
    if has_phone: content_score += 15
    if has_education: content_score += 20
    if has_skills: content_score += 20
    if has_projects: content_score += 15
    if has_experience: content_score += 15

    # ── 2. Font Hygiene Inspection ────────────────────────────────
    font_details = _analyze_pdf_fonts(file_path) if is_pdf else {
        "fonts_detected": ["DOCX Standard Typography"],
        "font_count": 1,
        "is_font_consistent": True,
        "has_ats_safe_font": True,
        "min_size": 10.0,
        "max_size": 16.0,
        "avg_size": 11.5,
        "size_warning": None,
        "has_tables": False,
        "table_count": 0,
    }

    font_hygiene_score = 100
    if not font_details["is_font_consistent"]:
        font_hygiene_score -= 25
    if not font_details["has_ats_safe_font"]:
        font_hygiene_score -= 20
    if font_details.get("size_warning"):
        font_hygiene_score -= 20
    if font_details.get("has_tables"):
        font_hygiene_score -= 15
    font_hygiene_score = max(20, font_hygiene_score)

    # ── 3. Keyword & Density Optimization ─────────────────────────
    kw_density = _keyword_density(text)
    words = re.findall(r"\b\w+\b", text)
    word_count = len(words)
    good_density = (1.5 <= kw_density <= 7.0)
    good_word_count = (IDEAL_WORD_COUNT[0] <= word_count <= IDEAL_WORD_COUNT[1])

    keyword_score = 60
    if good_density: keyword_score += 20
    if good_word_count: keyword_score += 20

    # ── 4. Weighted Composite Score ───────────────────────────────
    # Content (45%), Font Hygiene (30%), Keywords & Length (25%)
    overall_score = round(
        (content_score * 0.45) + (font_hygiene_score * 0.30) + (keyword_score * 0.25)
    )
    overall_score = min(100, max(15, overall_score))

    # ── 5. Actionable Suggestions ─────────────────────────────────
    suggestions: List[str] = []
    if not has_email:
        suggestions.append("Add a professional email address at the top.")
    if not has_phone:
        suggestions.append("Include your contact phone number with country code.")
    if not has_education:
        suggestions.append("Add a clear 'Education' section with degree, institute, and passing year.")
    if not has_skills:
        suggestions.append("Create an explicit 'Technical Skills' section formatted with bullet points.")
    if not has_projects:
        suggestions.append("Add a 'Projects' section describing real-world applications or academic work.")
    if not has_experience:
        suggestions.append("Add an 'Experience' or 'Internships' section to improve corporate ATS matching.")

    # Font suggestions
    if not font_details["is_font_consistent"]:
        suggestions.append(
            f"Font Inconsistency: {font_details['font_count']} different font families detected "
            f"({', '.join(font_details['fonts_detected'][:4])}). Keep it to 1–2 consistent fonts."
        )
    if font_details.get("size_warning"):
        suggestions.append(font_details["size_warning"])
    if font_details.get("has_tables"):
        suggestions.append(
            f"Multi-Column Layout: {font_details['table_count']} table structure(s) detected. "
            "Many legacy ATS parsers scramble table columns. Prefer single-column formatting."
        )

    # Density & length suggestions
    if kw_density < 1.5:
        suggestions.append(
            f"Low technical keyword saturation ({kw_density}%). "
            "Incorporate more industry tools and libraries matching your target job role."
        )
    elif kw_density > 7.0:
        suggestions.append(
            f"High keyword density ({kw_density}%). Avoid excessive keyword stuffing to pass human review."
        )
    if word_count < IDEAL_WORD_COUNT[0]:
        suggestions.append(f"Resume is brief ({word_count} words). Expand on project contributions and results.")
    elif word_count > IDEAL_WORD_COUNT[1]:
        suggestions.append(f"Resume is extensive ({word_count} words). Keep within 1–2 pages for optimal ATS parsing.")

    if not suggestions:
        suggestions.append("Excellent! Your resume exhibits high ATS compatibility, clean typography, and balanced keywords.")

    # ── 6. LLM Copilot Deep ATS Improvements ──────────────────────
    ai_improvements = None
    try:
        try:
            from src.llm_copilot import generate_ats_deep_improvements
        except ImportError:
            from llm_copilot import generate_ats_deep_improvements
        ai_improvements = generate_ats_deep_improvements(
            resume_text=text,
            font_details=font_details,
            ats_score=overall_score,
            target_role=target_role,
            lang=lang,
        )
    except Exception as e:
        print(f"[ATS AI Engine] Error generating deep improvements: {e}")

    return {
        "ats_score": overall_score,
        "content_score": content_score,
        "font_hygiene_score": font_hygiene_score,
        "keyword_score": keyword_score,
        "has_email": has_email,
        "has_phone": has_phone,
        "has_linkedin": has_linkedin,
        "has_github": has_github,
        "has_education": has_education,
        "has_skills": has_skills,
        "has_projects": has_projects,
        "has_experience": has_experience,
        "keyword_density": kw_density,
        "word_count": word_count,
        "font_details": font_details,
        "suggestions": suggestions,
        "ai_improvements": ai_improvements,
    }
