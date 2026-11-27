# skillgap/src/semantic_matcher.py
"""
Semantic Skill Matching Engine — CareerAI
-------------------------------------------
Replaces exact keyword matching with Sentence-BERT cosine similarity.

Model: all-MiniLM-L6-v2  (384-dimensional embeddings, fast, accurate)
Thresholds (from SRS/SDS report):
    >= 0.80  → Full Match
    0.60–0.79 → Partial Match (counted as 0.5 of a matched skill)
    <  0.60  → No Match (skill gap)

Fit Score Formula (70:30 weighted, as per project report):
    FitScore = (Required_match% × 0.70 + Preferred_match% × 0.30) × 100

Recommendation Threshold:
    FitScore >= 60 → "Yes"  else "No"

Install:
    pip install sentence-transformers
"""

from __future__ import annotations
import os
from functools import lru_cache
from typing import List, Tuple

import numpy as np

REQUIRED_WEIGHT = 0.70
PREFERRED_WEIGHT = 0.30
FIT_THRESHOLD = 60.0

# Match tiers
FULL_MATCH_THRESHOLD = 0.80
PARTIAL_MATCH_THRESHOLD = 0.60
PARTIAL_MATCH_CREDIT = 0.5   # a partial match counts as half a match


# ── SBERT model (lazy-loaded once, cached forever) ────────────────────────────
@lru_cache(maxsize=1)
def _load_model():
    """
    Lazy-loads SBERT. Runs only on first call, then cached.
    Falls back to keyword matching if sentence-transformers is not installed.
    """
    try:
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer("all-MiniLM-L6-v2")
        print("[SemanticMatcher] SBERT model loaded: all-MiniLM-L6-v2")
        return model
    except ImportError:
        print("[SemanticMatcher] WARNING: sentence-transformers not installed. "
              "Falling back to exact keyword matching.")
        return None


def _cosine(a: np.ndarray, b: np.ndarray) -> float:
    """Cosine similarity between two 1-D vectors."""
    denom = np.linalg.norm(a) * np.linalg.norm(b)
    if denom == 0:
        return 0.0
    return float(np.dot(a, b) / denom)


def _parse_skills(skills_str: str) -> List[str]:
    """'Python, SQL, Machine Learning' → ['Python', 'SQL', 'Machine Learning']"""
    if not skills_str or (isinstance(skills_str, float)):
        return []
    return [s.strip() for s in str(skills_str).split(",") if s.strip()]


def _semantic_match(
    candidate_skills: List[str],
    target_skills: List[str],
    model,
) -> Tuple[List[str], List[str], float]:
    """
    Returns:
        matched_names   — target skills the candidate has (fully or partially)
        missing_names   — target skills the candidate is missing
        match_score     — float 0.0–1.0 representing weighted coverage
    """
    if not target_skills:
        return [], [], 1.0
    if not candidate_skills:
        return [], target_skills, 0.0

    if model is None:
        # ── Fallback: exact lowercase matching ──────────────────
        cand_lower = {s.lower() for s in candidate_skills}
        matched, missing = [], []
        for skill in target_skills:
            if skill.lower() in cand_lower:
                matched.append(skill)
            else:
                missing.append(skill)
        score = len(matched) / len(target_skills) if target_skills else 1.0
        return matched, missing, score

    # ── SBERT semantic matching ───────────────────────────────────
    all_texts = candidate_skills + target_skills
    embeddings = model.encode(all_texts, normalize_embeddings=True)

    cand_embs = embeddings[:len(candidate_skills)]
    tgt_embs = embeddings[len(candidate_skills):]

    matched, missing = [], []
    effective_matches = 0.0

    for i, (tgt_skill, tgt_emb) in enumerate(zip(target_skills, tgt_embs)):
        # Find best cosine similarity across all candidate skills
        sims = [_cosine(c_emb, tgt_emb) for c_emb in cand_embs]
        best_sim = max(sims) if sims else 0.0

        if best_sim >= FULL_MATCH_THRESHOLD:
            matched.append(tgt_skill)
            effective_matches += 1.0
        elif best_sim >= PARTIAL_MATCH_THRESHOLD:
            matched.append(f"{tgt_skill} (partial)")
            effective_matches += PARTIAL_MATCH_CREDIT
        else:
            missing.append(tgt_skill)

    score = effective_matches / len(target_skills)
    return matched, missing, score


def compute_semantic_fit(student: dict, role: dict) -> dict:
    """
    Main entry point called by FastAPI.

    student: dict with keys student_name, skills, experience_years, ...
    role:    dict with keys job_role, required_skills, preferred_skills

    Returns a dict: {
        fit_score, recommendation,
        matched_skills, missing_required, missing_preferred
    }
    """
    model = _load_model()

    # Parse skills
    candidate_skills = _parse_skills(student.get("skills", ""))
    required_skills = _parse_skills(role.get("required_skills", ""))
    preferred_skills = _parse_skills(role.get("preferred_skills", ""))

    # Match required
    matched_req, missing_req, req_score = _semantic_match(
        candidate_skills, required_skills, model
    )

    # Match preferred
    matched_pref, missing_pref, pref_score = _semantic_match(
        candidate_skills, preferred_skills, model
    )

    # Weighted fit score
    fit_score = round(
        (req_score * REQUIRED_WEIGHT + pref_score * PREFERRED_WEIGHT) * 100, 1
    )
    recommendation = "Yes" if fit_score >= FIT_THRESHOLD else "No"

    # Combined matched list (deduplicated)
    all_matched = list(dict.fromkeys(matched_req + matched_pref))

    return {
        "fit_score": fit_score,
        "recommendation": recommendation,
        "matched_skills": all_matched,
        "missing_required": missing_req,
        "missing_preferred": missing_pref,
    }
