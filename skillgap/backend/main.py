# skillgap/backend/main.py
# FastAPI application — CareerAI REST API server.
# Run from project root: uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000

import os
import sys
import shutil
import tempfile
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session
import pandas as pd

# Allow importing from /src
sys.path.append(str(Path(__file__).resolve().parent.parent / "src"))

from resume_parser import parse_resume_to_student_profile
from semantic_matcher import compute_semantic_fit
from ats_checker import check_ats_compatibility
from roadmap_engine import generate_roadmap
from ml_engine import predict_compatibility_and_explain
from database import init_db, get_db, User, MatchRecord
from auth import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
    get_optional_user,
)
from neo4j_engine import query_skill_prerequisites, seed_graph_database, get_full_prerequisite_chain
from ocr_engine import is_ocr_available
from github_scraper import scrape_github_profile
from job_discovery import get_job_opportunities, JOB_UNLOCK_THRESHOLD
from market_intelligence import get_city_market_data, compute_all_roles_fit
from llm_copilot import (
    compare_two_resumes,
    rewrite_bullet_points,
    generate_deep_resume_critique,
    compare_multiple_resumes_head_to_head,
    rewrite_bullet_points_with_llm,
    get_gemini_api_status,
    set_gemini_api_key,
    test_gemini_api_key,
)

# ── App setup ──────────────────────────────────────────────────────────────────
app = FastAPI(
    title="CareerAI API",
    description="Intelligent Skill-Gap Analysis & Career Recommendation Platform with SBERT, XGBoost, SHAP, Relational DB, and Neo4j Graph.",
    version="2.1.0",
)

# ── Initialize Relational Database Tables at Startup ───────────────────────────
init_db()

# ── CORS — allow Flutter Web & Desktop to call this API ─────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Load industry roles once at startup ────────────────────────────────────────
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
ROLES_CSV = DATA_DIR / "industry_roles.csv"

def _load_roles_df() -> pd.DataFrame:
    return pd.read_csv(ROLES_CSV)

roles_df: pd.DataFrame = _load_roles_df()


# ── Pydantic Request Schemas ───────────────────────────────────────────────────
class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    role: Optional[str] = "student"  # student, recruiter, faculty_admin


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


# ══════════════════════════════════════════════════════════════════════════════
# AUTHENTICATION & USER MANAGEMENT (JWT + bcrypt + DB)
# ══════════════════════════════════════════════════════════════════════════════
@app.post("/api/auth/register", status_code=status.HTTP_201_CREATED)
def register_user(req: RegisterRequest, db: Session = Depends(get_db)):
    """Register a new user (Student, Recruiter, Faculty Admin)."""
    existing = db.query(User).filter(User.email == req.email).first()
    if existing:
        raise HTTPException(
            status_code=400, detail="An account with this email already exists."
        )

    user = User(
        email=req.email,
        hashed_password=hash_password(req.password),
        full_name=req.full_name,
        role=req.role or "student",
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token({"sub": user.email, "role": user.role, "uid": user.id})
    return {
        "message": "User registered successfully.",
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
        },
    }


@app.post("/api/auth/login")
def login_user(req: LoginRequest, db: Session = Depends(get_db)):
    """Log in with email and password, returning a JWT Bearer token."""
    user = db.query(User).filter(User.email == req.email).first()
    if not user or not verify_password(req.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    token = create_access_token({"sub": user.email, "role": user.role, "uid": user.id})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
        },
    }


@app.get("/api/auth/me")
def get_profile(current_user: User = Depends(get_current_user)):
    """Protected endpoint returning the profile of the authenticated user."""
    return {
        "id": current_user.id,
        "email": current_user.email,
        "full_name": current_user.full_name,
        "role": current_user.role,
        "created_at": current_user.created_at.isoformat(),
    }


# ══════════════════════════════════════════════════════════════════════════════
# HISTORICAL EVALUATIONS / MATCH RECORDS
# ══════════════════════════════════════════════════════════════════════════════
@app.get("/api/matches/history")
def get_match_history(
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """Fetches previously saved evaluations from PostgreSQL / SQLite."""
    query = db.query(MatchRecord)
    if current_user:
        query = query.filter(MatchRecord.user_id == current_user.id)
    records = query.order_by(MatchRecord.created_at.desc()).limit(20).all()

    return {
        "total": len(records),
        "history": [
            {
                "id": r.id,
                "candidate_name": r.candidate_name,
                "target_role": r.target_role,
                "fit_score": r.fit_score,
                "ml_fit_probability": r.ml_fit_probability,
                "recommendation": r.recommendation,
                "experience_years": r.experience_years,
                "created_at": r.created_at.isoformat(),
            }
            for r in records
        ],
    }


# ══════════════════════════════════════════════════════════════════════════════
# NEO4J GRAPH DATABASE ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════════
@app.get("/api/graph/prerequisites")
def get_skill_prerequisites(skill: str):
    """Query prerequisites using Neo4j Cypher (with ontology fallback)."""
    return query_skill_prerequisites(skill)


@app.get("/api/graph/prerequisites/chain")
def get_prerequisite_chain(skill: str):
    """Computes a multi-tier topological prerequisite learning chain (Foundational -> Advanced)."""
    chain = get_full_prerequisite_chain(skill)
    return {"target_skill": skill, "total_steps": len(chain), "learning_chain": chain}


@app.post("/api/graph/seed")
def seed_neo4j():
    """Seed the skill relationships into the live Neo4j database."""
    return seed_graph_database()


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINT: POST /api/github/scrape
# Scrapes a candidate's public GitHub profile to verify real project skills.
# ══════════════════════════════════════════════════════════════════════════════
@app.post("/api/github/scrape")
def scrape_github(github_username: str = Form(...)):
    """
    Scrapes a GitHub profile and returns verified project skills, top languages,
    and repository summaries. Used to supplement resume-extracted skills.
    """
    if not github_username or not github_username.strip():
        raise HTTPException(status_code=400, detail="GitHub username is required.")
    result = scrape_github_profile(github_username.strip())
    return result


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINT: GET /api/jobs/unlock
# Returns job/internship links — only unlocked when fit_score > 80%.
# ══════════════════════════════════════════════════════════════════════════════
@app.get("/api/jobs/unlock")
def unlock_jobs(role: str, fit_score: float, city: Optional[str] = None, experience_years: float = 0.0):
    """
    Returns curated job and internship discovery links for the specified role and city.
    Links are only returned when fit_score >= 80.0 (the configured threshold).
    Below 80%, a roadmap-redirect message is returned instead.
    """
    if role not in roles_df["job_role"].values:
        raise HTTPException(status_code=400, detail=f"Unknown role: {role}")
    return get_job_opportunities(role=role, fit_score=fit_score, city=city, experience_years=experience_years)


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINT 1 — GET /api/roles
# Returns the list of 22 job roles for Flutter dropdowns.
# ══════════════════════════════════════════════════════════════════════════════
@app.get("/api/roles")
def get_roles():
    role_list = roles_df["job_role"].tolist()
    return {"roles": role_list}


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINT 2 — POST /api/analyze
# Accepts: multipart/form-data { file: PDF/DOCX/PNG/JPG, role: str }
# Returns: fit_score, XGBoost ML score, SHAP explanation, matched/missing skills
# Automatically saves evaluation into Database (SQLite / PostgreSQL)
# ══════════════════════════════════════════════════════════════════════════════
@app.post("/api/analyze")
async def analyze_resume(
    file: UploadFile = File(...),
    role: str = Form(...),
    github_username: Optional[str] = Form(None),
    city: Optional[str] = Form(None),
    lang: Optional[str] = Form("en"),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    # Validate role
    if role not in roles_df["job_role"].values:
        raise HTTPException(status_code=400, detail=f"Unknown role: {role}")

    # Check file format (supports PDF, Word, and Scanned Image formats via OCR)
    suffix = Path(file.filename).suffix.lower()
    allowed_suffixes = {".pdf", ".docx", ".doc", ".png", ".jpg", ".jpeg"}
    if suffix not in allowed_suffixes:
        raise HTTPException(
            status_code=422,
            detail=f"Unsupported format {suffix}. Supported formats: PDF, DOCX, PNG, JPG.",
        )

    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp_path = tmp.name

    try:
        # 1. Parse resume (with OCR fallback for scanned resumes)
        student_profile = parse_resume_to_student_profile(
            tmp_path, student_id="UPLOAD", roles_df=roles_df
        )

        # 2. GitHub scraping — verify real project skills from public repos
        github_result = None
        github_verified_skills: list = []
        github_verified_count = 0

        if github_username and github_username.strip():
            try:
                github_result = scrape_github_profile(github_username.strip())
                if not github_result.get("error"):
                    github_verified_skills = github_result.get("verified_skills", [])
                    github_verified_count = len(github_verified_skills)
                    # Merge GitHub-verified skills into the resume skill list
                    existing_skills = student_profile.get("skills", "")
                    existing_set = {s.strip().lower() for s in existing_skills.split(",") if s.strip()}
                    new_skills = [s for s in github_verified_skills if s.lower() not in existing_set]
                    if new_skills:
                        merged = existing_skills + ", " + ", ".join(new_skills) if existing_skills else ", ".join(new_skills)
                        student_profile["skills"] = merged
                    print(f"[GitHub] Verified {github_verified_count} skills from {github_username}")
            except Exception as gh_err:
                print(f"[GitHub] Scraping failed for '{github_username}': {gh_err}")
                github_result = {"error": str(gh_err), "verified_skills": []}

        # 3. Get benchmark role data
        role_row = roles_df[roles_df["job_role"] == role].iloc[0].to_dict()

        # 4. Sentence-BERT semantic matching & fit score
        result = compute_semantic_fit(student_profile, role_row)

        # 5. XGBoost Machine Learning classification & SHAP explanation
        req_total = len(result["matched_skills"]) + len(result["missing_required"])
        req_match_pct = (len(result["matched_skills"]) / req_total) if req_total > 0 else 0.5
        pref_total = len(result["missing_preferred"]) + 1
        pref_match_pct = max(0.0, 1.0 - (len(result["missing_preferred"]) / pref_total))

        proj_text = student_profile.get("projects", "")
        projects_count = len(proj_text.split("|")) if proj_text and proj_text != "Not found" else 1
        candidate_skills_list = [s.strip() for s in student_profile.get("skills", "").split(",") if s.strip()]

        ml_features = {
            "required_match_pct": req_match_pct,
            "preferred_match_pct": pref_match_pct,
            "experience_years": float(student_profile.get("experience_years", 0.0)),
            "total_candidate_skills": len(candidate_skills_list),
            "missing_required_count": len(result["missing_required"]),
            "missing_preferred_count": len(result["missing_preferred"]),
            "projects_count": projects_count,
            "keyword_density": 2.8,
        }
        ml_result = predict_compatibility_and_explain(ml_features)

        # 6. Threshold-gated Job & Internship Discovery (unlocks when fit_score > 80%)
        fit_score_value = result["fit_score"]
        job_discovery = get_job_opportunities(
            role=role,
            fit_score=fit_score_value,
            city=city,
            experience_years=float(student_profile.get("experience_years", 0.0)),
        )

        # 7. Persist record to Relational Database (PostgreSQL / SQLite)
        try:
            record = MatchRecord(
                user_id=current_user.id if current_user else None,
                candidate_name=student_profile["student_name"],
                target_role=role,
                fit_score=result["fit_score"],
                ml_fit_probability=ml_result["ml_fit_probability"],
                recommendation=result["recommendation"],
                matched_skills=", ".join(result["matched_skills"]),
                missing_required=", ".join(result["missing_required"]),
                missing_preferred=", ".join(result["missing_preferred"]),
                experience_years=float(student_profile.get("experience_years", 0.0)),
            )
            db.add(record)
            db.commit()
        except Exception as db_err:
            print(f"[Database] Warning: match record persistence skipped ({db_err})")

        return {
            "candidate_name": student_profile["student_name"],
            "target_role": role,
            "fit_score": result["fit_score"],
            "recommendation": result["recommendation"],
            "matched_skills": result["matched_skills"],
            "missing_required": result["missing_required"],
            "missing_preferred": result["missing_preferred"],
            "experience_years": student_profile["experience_years"],
            # XGBoost & SHAP Explainable AI
            "ml_fit_probability": ml_result["ml_fit_probability"],
            "ml_recommendation": ml_result["ml_recommendation"],
            "shap_positive_factors": ml_result["positive_factors"],
            "shap_negative_factors": ml_result["negative_factors"],
            "shap_contributions": ml_result["feature_contributions"],
            # GitHub Scraper results
            "github": {
                "username": github_username or "",
                "verified_skills": github_verified_skills,
                "total_repos": github_result.get("total_repos", 0) if github_result else 0,
                "top_languages": github_result.get("top_languages", []) if github_result else [],
                "repositories": github_result.get("repositories", [])[:5] if github_result else [],
                "error": github_result.get("error") if github_result else None,
            },
            # Threshold-gated Job & Internship Discovery
            "job_discovery": job_discovery,
        }
    finally:
        os.unlink(tmp_path)


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINT 3 — POST /api/ats-check
# Accepts: multipart/form-data { file: PDF/DOCX/PNG/JPG, role: str, lang: str }
# Returns: ats_score (0-100) + checklist + LLM deep improvements
# ══════════════════════════════════════════════════════════════════════════════
@app.post("/api/ats-check")
async def ats_check(
    file: UploadFile = File(...),
    role: Optional[str] = Form("Software Engineer"),
    lang: Optional[str] = Form("en"),
):
    suffix = Path(file.filename).suffix.lower()
    allowed_suffixes = {".pdf", ".docx", ".doc", ".png", ".jpg", ".jpeg"}
    if suffix not in allowed_suffixes:
        raise HTTPException(status_code=422, detail="Only PDF, DOCX, and images are supported.")

    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp_path = tmp.name

    try:
        result = check_ats_compatibility(tmp_path, target_role=role or "Software Engineer", lang=lang or "en")
        return result
    finally:
        os.unlink(tmp_path)


# ══════════════════════════════════════════════════════════════════════════════
# SETTINGS ENDPOINTS — GEMINI API KEY MANAGEMENT
# ══════════════════════════════════════════════════════════════════════════════
@app.get("/api/settings/api-key-status")
def api_key_status():
    """Returns whether Gemini API key is configured and verified."""
    return get_gemini_api_status()


class ApiKeyPayload(BaseModel):
    api_key: str


@app.post("/api/settings/api-key")
def configure_api_key(payload: ApiKeyPayload):
    """Saves and validates a Gemini API key at runtime, persisting it to .env."""
    success, message = set_gemini_api_key(payload.api_key, persist=True)
    if not success:
        raise HTTPException(status_code=400, detail=message)
    return {"success": True, "message": message, "status": get_gemini_api_status()}


@app.post("/api/settings/test-key")
def test_key_endpoint(payload: ApiKeyPayload):
    """Tests an API key without persisting it."""
    valid, message = test_gemini_api_key(payload.api_key)
    return {"valid": valid, "message": message}


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINT 4 — GET /api/roadmap?role=Data+Scientist
# Returns a step-by-step learning roadmap for the chosen role.
# ══════════════════════════════════════════════════════════════════════════════
@app.get("/api/roadmap")
def get_roadmap(role: str, lang: Optional[str] = "en"):
    if role not in roles_df["job_role"].values:
        raise HTTPException(status_code=400, detail=f"Unknown role: {role}")

    roadmap = generate_roadmap(role, lang=lang or "en")
    return roadmap


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINT 5 — POST /api/recruiter/batch-rank
# Accepts: multiple PDF/DOCX files + target role
# Returns: sorted candidate leaderboard with XGBoost probabilities and SHAP advantages
# ══════════════════════════════════════════════════════════════════════════════
@app.post("/api/recruiter/batch-rank")
async def batch_rank(
    files: List[UploadFile] = File(...),
    role: str = Form(...),
):
    if role not in roles_df["job_role"].values:
        raise HTTPException(status_code=400, detail=f"Unknown role: {role}")

    role_row = roles_df[roles_df["job_role"] == role].iloc[0].to_dict()
    candidates = []

    for uploaded_file in files:
        suffix = Path(uploaded_file.filename).suffix.lower()
        if suffix not in {".pdf", ".docx", ".doc", ".png", ".jpg", ".jpeg"}:
            continue

        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            shutil.copyfileobj(uploaded_file.file, tmp)
            tmp_path = tmp.name

        try:
            profile = parse_resume_to_student_profile(
                tmp_path, student_id=uploaded_file.filename, roles_df=roles_df
            )
            result = compute_semantic_fit(profile, role_row)

            # Compute XGBoost fit probability
            req_total = len(result["matched_skills"]) + len(result["missing_required"])
            req_match_pct = (len(result["matched_skills"]) / req_total) if req_total > 0 else 0.5
            pref_total = len(result["missing_preferred"]) + 1
            pref_match_pct = max(0.0, 1.0 - (len(result["missing_preferred"]) / pref_total))

            ml_features = {
                "required_match_pct": req_match_pct,
                "preferred_match_pct": pref_match_pct,
                "experience_years": float(profile.get("experience_years", 0.0)),
                "total_candidate_skills": len([s for s in profile.get("skills", "").split(",") if s.strip()]),
                "missing_required_count": len(result["missing_required"]),
                "missing_preferred_count": len(result["missing_preferred"]),
                "projects_count": 2,
                "keyword_density": 2.5,
            }
            ml_res = predict_compatibility_and_explain(ml_features)

            candidates.append(
                {
                    "candidate_name": profile["student_name"],
                    "fit_score": result["fit_score"],
                    "ml_fit_probability": ml_res["ml_fit_probability"],
                    "recommendation": result["recommendation"],
                    "matched_skills": result["matched_skills"],
                    "missing_required": result["missing_required"],
                    "top_shap_advantage": ml_res["positive_factors"][0]["label"] if ml_res["positive_factors"] else "Balanced profile",
                }
            )
        finally:
            os.unlink(tmp_path)

    # Sort by fit_score descending and assign ranks
    candidates.sort(key=lambda x: x["fit_score"], reverse=True)
    for i, c in enumerate(candidates):
        c["rank"] = i + 1

    # Generate CSV export
    csv_lines = ["Rank,Candidate Name,Fit Score,XGBoost Score,Recommendation,Missing Core Skills"]
    for c in candidates:
        missing_str = "; ".join(c["missing_required"]) if c["missing_required"] else "None"
        csv_lines.append(
            f"{c['rank']},{c['candidate_name']},{c['fit_score']}%,{c['ml_fit_probability']}%,{c['recommendation']},\"{missing_str}\""
        )
    export_csv = "\n".join(csv_lines)

    return {"role": role, "total": len(candidates), "candidates": candidates, "export_csv": export_csv}


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINT 6 — POST /api/recruiter/custom-jd-rank
# Accepts: custom Job Description (pasted text OR uploaded JD document) + batch resumes
# Dynamically parses JD via spaCy NER and ranks candidates against it
# ══════════════════════════════════════════════════════════════════════════════
@app.post("/api/recruiter/custom-jd-rank")
async def rank_against_custom_jd(
    files: List[UploadFile] = File(...),
    jd_text: Optional[str] = Form(None),
    jd_file: Optional[UploadFile] = File(None),
):
    from resume_parser import _extract_text, build_skill_vocabulary, extract_entities_with_spacy

    raw_jd = jd_text or ""
    if jd_file and jd_file.filename:
        suffix = Path(jd_file.filename).suffix.lower()
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            shutil.copyfileobj(jd_file.file, tmp)
            tmp_jd_path = tmp.name
        try:
            raw_jd = _extract_text(tmp_jd_path)
        finally:
            os.unlink(tmp_jd_path)

    if not raw_jd.strip():
        raise HTTPException(status_code=400, detail="Please provide either job description text or an uploaded JD file.")

    # 1. Run spaCy NER on the Job Description to extract requirements
    vocab = build_skill_vocabulary(roles_df)
    jd_entities = extract_entities_with_spacy(raw_jd, vocab)
    extracted_skills = jd_entities["skills"]

    if not extracted_skills:
        extracted_skills = ["Python", "SQL", "Problem Solving", "Git"]

    # Split into required (first 65%) and preferred (remaining)
    split_idx = max(1, int(len(extracted_skills) * 0.65))
    req_skills = extracted_skills[:split_idx]
    pref_skills = extracted_skills[split_idx:] if split_idx < len(extracted_skills) else []

    # Detect title from first non-empty line
    lines = [l.strip() for l in raw_jd.splitlines() if l.strip()]
    jd_title = lines[0][:60] if lines else "Custom Job Role"

    custom_role = {
        "job_role": jd_title,
        "required_skills": ", ".join(req_skills),
        "preferred_skills": ", ".join(pref_skills),
    }

    # 2. Evaluate all candidate resumes against the custom JD
    candidates = []
    for uploaded_file in files:
        suffix = Path(uploaded_file.filename).suffix.lower()
        if suffix not in {".pdf", ".docx", ".doc", ".png", ".jpg", ".jpeg"}:
            continue

        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            shutil.copyfileobj(uploaded_file.file, tmp)
            tmp_path = tmp.name

        try:
            profile = parse_resume_to_student_profile(tmp_path, student_id=uploaded_file.filename, roles_df=roles_df)
            result = compute_semantic_fit(profile, custom_role)

            req_total = len(result["matched_skills"]) + len(result["missing_required"])
            req_match_pct = (len(result["matched_skills"]) / req_total) if req_total > 0 else 0.5
            pref_total = len(result["missing_preferred"]) + 1
            pref_match_pct = max(0.0, 1.0 - (len(result["missing_preferred"]) / pref_total))

            ml_features = {
                "required_match_pct": req_match_pct,
                "preferred_match_pct": pref_match_pct,
                "experience_years": float(profile.get("experience_years", 0.0)),
                "total_candidate_skills": len([s for s in profile.get("skills", "").split(",") if s.strip()]),
                "missing_required_count": len(result["missing_required"]),
                "missing_preferred_count": len(result["missing_preferred"]),
                "projects_count": 2,
                "keyword_density": 2.5,
            }
            ml_res = predict_compatibility_and_explain(ml_features)

            candidates.append({
                "candidate_name": profile["student_name"],
                "fit_score": result["fit_score"],
                "ml_fit_probability": ml_res["ml_fit_probability"],
                "recommendation": result["recommendation"],
                "matched_skills": result["matched_skills"],
                "missing_required": result["missing_required"],
                "top_shap_advantage": ml_res["positive_factors"][0]["label"] if ml_res["positive_factors"] else "Relevant background",
            })
        finally:
            os.unlink(tmp_path)

    candidates.sort(key=lambda x: x["fit_score"], reverse=True)
    for i, c in enumerate(candidates):
        c["rank"] = i + 1

    # 3. Generate exportable CSV content
    csv_lines = ["Rank,Candidate Name,Fit Score,XGBoost Score,Recommendation,Missing Core Skills"]
    for c in candidates:
        missing_str = "; ".join(c["missing_required"]) if c["missing_required"] else "None"
        csv_lines.append(f"{c['rank']},{c['candidate_name']},{c['fit_score']}%,{c['ml_fit_probability']}%,{c['recommendation']},\"{missing_str}\"")
    export_csv = "\n".join(csv_lines)

    return {
        "jd_title": jd_title,
        "parsed_required_skills": req_skills,
        "parsed_preferred_skills": pref_skills,
        "total_candidates": len(candidates),
        "candidates": candidates,
        "export_csv": export_csv,
    }


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINT 7 — GET /api/market/location
# City-wise skill demand percentages & salary bands (Bengaluru, Pune, Hyderabad, NCR, Jaipur)
# ══════════════════════════════════════════════════════════════════════════════
@app.get("/api/market/location")
def get_market_trends(city: Optional[str] = None):
    """
    Returns geographical skill demand and salary bands derived from the 871 Naukri postings.
    Supports Bengaluru, Hyderabad, Pune, NCR, and Jaipur.
    """
    return get_city_market_data(city)


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINT 8 — POST /api/analyze/all-roles
# Evaluates candidate resume across all 22 benchmark roles (All-Role Explorer)
# ══════════════════════════════════════════════════════════════════════════════
@app.post("/api/analyze/all-roles")
async def explore_all_roles(file: UploadFile = File(...)):
    """
    Evaluates candidate's extracted profile across all 22 benchmark technical roles.
    Returns ranked role alignments for the All-Role Explorer view.
    """
    suffix = Path(file.filename).suffix.lower()
    allowed_suffixes = {".pdf", ".docx", ".doc", ".png", ".jpg", ".jpeg"}
    if suffix not in allowed_suffixes:
        raise HTTPException(status_code=422, detail="Unsupported format.")

    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp_path = tmp.name

    try:
        profile = parse_resume_to_student_profile(tmp_path, student_id="ALL_ROLES", roles_df=roles_df)
        ranked_roles = compute_all_roles_fit(profile, roles_df)
        return {
            "candidate_name": profile["student_name"],
            "total_roles_evaluated": len(ranked_roles),
            "top_recommended_role": ranked_roles[0]["job_role"] if ranked_roles else "",
            "role_rankings": ranked_roles,
        }
    finally:
        os.unlink(tmp_path)


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINT 9 — POST /api/compare
# Side-by-Side comparison of two resumes (Resume A vs Resume B) with delta scores & critique
# ══════════════════════════════════════════════════════════════════════════════
@app.post("/api/compare")
async def compare_resumes(
    file_a: UploadFile = File(...),
    file_b: UploadFile = File(...),
    role: str = Form(...),
):
    """
    Compares two resumes side by side against a target role.
    Computes fit score delta, ATS score delta, gained/lost skills, and provides AI critique.
    """
    if role not in roles_df["job_role"].values:
        raise HTTPException(status_code=400, detail=f"Unknown role: {role}")

    role_row = roles_df[roles_df["job_role"] == role].iloc[0].to_dict()

    with tempfile.NamedTemporaryFile(delete=False, suffix=Path(file_a.filename).suffix) as tmp_a:
        shutil.copyfileobj(file_a.file, tmp_a)
        path_a = tmp_a.name

    with tempfile.NamedTemporaryFile(delete=False, suffix=Path(file_b.filename).suffix) as tmp_b:
        shutil.copyfileobj(file_b.file, tmp_b)
        path_b = tmp_b.name

    try:
        profile_a = parse_resume_to_student_profile(path_a, student_id="A", roles_df=roles_df)
        profile_b = parse_resume_to_student_profile(path_b, student_id="B", roles_df=roles_df)

        fit_a = compute_semantic_fit(profile_a, role_row)
        fit_b = compute_semantic_fit(profile_b, role_row)

        ats_a = check_ats_compatibility(path_a)
        ats_b = check_ats_compatibility(path_b)

        comparison = compare_two_resumes(
            profile_a=profile_a,
            profile_b=profile_b,
            fit_a=fit_a,
            fit_b=fit_b,
            ats_a=ats_a,
            ats_b=ats_b,
            role=role,
        )
        return comparison
    finally:
        os.unlink(path_a)
        os.unlink(path_b)


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINT 10 — POST /api/llm/rewrite-bullets
# LLM Copilot: rewrites passive resume bullet points into high-impact metric statements
# ══════════════════════════════════════════════════════════════════════════════
class RewriteRequest(BaseModel):
    bullets: List[str]
    target_role: Optional[str] = "Software Engineer"
    lang: Optional[str] = "en"

@app.post("/api/llm/rewrite-bullets")
def rewrite_bullets(req: RewriteRequest):
    """Transforms weak resume bullet points into impact-driven statements via Gemini LLM."""
    if not req.bullets:
        raise HTTPException(status_code=400, detail="Please provide at least one bullet point.")
    results = rewrite_bullet_points_with_llm(req.bullets, req.target_role or "Software Engineer", req.lang or "en")
    return {"target_role": req.target_role, "rewritten_bullets": results}


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINT 11 — POST /api/copilot/critique
# Gemini LLM Deep Single Resume Critique & Before-vs-After Bullet Transformations
# ══════════════════════════════════════════════════════════════════════════════
@app.post("/api/copilot/critique")
async def copilot_deep_critique(
    file: UploadFile = File(...),
    role: str = Form(...),
    lang: Optional[str] = Form("en"),
):
    """
    Produces an in-depth, multi-paragraph AI critique powered by Google Gemini:
    - Executive summary & exact ATS diagnosis
    - Concrete Before-vs-After bullet point transformations (STAR / XYZ formula)
    - Critical missing keywords tailored to the role
    - Action plan to achieve an 85%+ score
    """
    if role not in roles_df["job_role"].values:
        raise HTTPException(status_code=400, detail=f"Unknown role: {role}")

    suffix = Path(file.filename).suffix.lower()
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp_path = tmp.name

    try:
        profile = parse_resume_to_student_profile(tmp_path, student_id="CRITIQUE", roles_df=roles_df)
        role_row = roles_df[roles_df["job_role"] == role].iloc[0].to_dict()
        fit_result = compute_semantic_fit(profile, role_row)
        ats_result = check_ats_compatibility(tmp_path)

        critique = generate_deep_resume_critique(
            student_profile=profile,
            fit_result=fit_result,
            ats_result=ats_result,
            target_role=role,
            lang=lang or "en",
        )
        return {
            "candidate_name": profile.get("student_name", "Candidate"),
            "target_role": role,
            "fit_score": fit_result["fit_score"],
            "ats_score": ats_result["ats_score"],
            "critique": critique,
        }
    finally:
        os.unlink(tmp_path)


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINT 12 — POST /api/copilot/compare-resumes
# Multi-Resume / Peer Comparison (2 to 3 resumes) with Winner Declaration
# ══════════════════════════════════════════════════════════════════════════════
@app.post("/api/copilot/compare-resumes")
async def copilot_compare_multiple(
    files: List[UploadFile] = File(...),
    role: str = Form(...),
    lang: Optional[str] = Form("en"),
):
    """
    Compares 2 or 3 resumes head-to-head (e.g. My Resume vs. Friend's Resume, or Version 1 vs. Version 2).
    Declares a clear winner, comparative advantage matrix, and specific fixes for each candidate.
    """
    if len(files) < 2 or len(files) > 3:
        raise HTTPException(status_code=400, detail="Please upload exactly 2 or 3 resumes for head-to-head comparison.")

    if role not in roles_df["job_role"].values:
        raise HTTPException(status_code=400, detail=f"Unknown role: {role}")

    role_row = roles_df[roles_df["job_role"] == role].iloc[0].to_dict()
    candidates_data = []

    for idx, f in enumerate(files):
        suffix = Path(f.filename).suffix.lower()
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            shutil.copyfileobj(f.file, tmp)
            tmp_path = tmp.name
        try:
            profile = parse_resume_to_student_profile(tmp_path, student_id=f"COMP_{idx}", roles_df=roles_df)
            fit = compute_semantic_fit(profile, role_row)
            ats = check_ats_compatibility(tmp_path)
            candidates_data.append({
                "name": profile.get("student_name") or f"Candidate {idx+1} ({f.filename})",
                "filename": f.filename,
                "fit_score": fit["fit_score"],
                "ats_score": ats["ats_score"],
                "matched_skills": fit["matched_skills"],
                "missing_required": fit["missing_required"],
                "missing_preferred": fit["missing_preferred"],
                "experience_years": profile.get("experience_years", 0.0),
            })
        finally:
            os.unlink(tmp_path)

    comparison_result = compare_multiple_resumes_head_to_head(
        candidates_data=candidates_data,
        target_role=role,
        lang=lang or "en",
    )
    return comparison_result


# ── System Health & Capabilities Check ─────────────────────────────────────────
@app.get("/api/health")
@app.get("/api")
def health_check():
    return {
        "status": "CareerAI API is running",
        "version": "2.1.0",
        "capabilities": {
            "semantic_nlp": "Sentence-BERT all-MiniLM-L6-v2",
            "machine_learning": "XGBoost Classifier + SHAP TreeExplainer",
            "relational_db": "SQLAlchemy (PostgreSQL / SQLite) with JWT Auth",
            "graph_database": "Neo4j Cypher Engine (PREREQUISITE_FOR ontology)",
            "ocr_support": "Tesseract OCR & Pillow image pipeline",
        },
        "endpoints": [
            "POST /api/auth/register",
            "POST /api/auth/login",
            "GET  /api/auth/me",
            "GET  /api/matches/history",
            "GET  /api/graph/prerequisites",
            "POST /api/graph/seed",
            "GET  /api/roles",
            "POST /api/analyze",
            "POST /api/ats-check",
            "GET  /api/roadmap?role=...",
            "POST /api/recruiter/batch-rank",
        ],
    }


# ── Mount Flutter Web Frontend (Unified Single Deployment) ─────────────────────
# Serves the built Flutter Web app directly from the FastAPI root URL.
flutter_web_dir = Path(__file__).resolve().parent.parent.parent / "career_ai_flutter" / "build" / "web"
if flutter_web_dir.is_dir() and (flutter_web_dir / "index.html").is_file():
    app.mount("/", StaticFiles(directory=str(flutter_web_dir), html=True), name="static_web")
else:
    @app.get("/")
    def root():
        return health_check()
