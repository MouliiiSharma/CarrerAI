"""
Step 4: Matching engine
-------------------------
Core logic: compare a student's skills against a job role's required + preferred
skills. Outputs a fit score, Yes/No recommendation, and the skill gap.

Weighting (tweak as needed after your intern-head discussion):
    - Required skills matched: 70% of score
    - Preferred skills matched: 30% of score
    - Yes/No cutoff: score >= 60 -> "Yes"

This mirrors the weighted-formula approach you used for ResuMentor's mentor
rating (transparent, no black-box model) -- easy to explain, easy to tune.
"""

import os
import pandas as pd

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(SCRIPT_DIR, "..", "data")

REQUIRED_WEIGHT = 0.7
PREFERRED_WEIGHT = 0.3
FIT_THRESHOLD = 60  # score out of 100


def _parse_skills(skills_str: str) -> set:
    """'Python, SQL, Excel' -> {'python', 'sql', 'excel'}"""
    if pd.isna(skills_str) or not skills_str.strip():
        return set()
    return {s.strip().lower() for s in skills_str.split(",") if s.strip()}


def match_student_to_role(student: dict, role: dict) -> dict:
    """
    student: dict with keys student_id, student_name, skills, ...
    role: dict with keys job_role, required_skills, preferred_skills, ...
    Returns a dict with fit_score, recommendation, missing_required, missing_preferred
    """
    student_skills = _parse_skills(student["skills"])
    required = _parse_skills(role["required_skills"])
    preferred = _parse_skills(role["preferred_skills"])

    required_matched = required & student_skills
    preferred_matched = preferred & student_skills

    required_pct = (len(required_matched) / len(required)) if required else 1.0
    preferred_pct = (len(preferred_matched) / len(preferred)) if preferred else 1.0

    fit_score = round((required_pct * REQUIRED_WEIGHT + preferred_pct * PREFERRED_WEIGHT) * 100, 1)
    recommendation = "Yes" if fit_score >= FIT_THRESHOLD else "No"

    missing_required = sorted(required - student_skills)
    missing_preferred = sorted(preferred - student_skills)

    return {
        "student_id": student["student_id"],
        "student_name": student["student_name"],
        "job_role": role["job_role"],
        "fit_score": fit_score,
        "recommendation": recommendation,
        "missing_required_skills": ", ".join(missing_required) if missing_required else "None",
        "missing_preferred_skills": ", ".join(missing_preferred) if missing_preferred else "None",
    }


def match_student_to_all_roles(student: dict, roles_df: pd.DataFrame) -> pd.DataFrame:
    """Match one student against every role -> sorted by fit_score desc."""
    results = [match_student_to_role(student, role) for _, role in roles_df.iterrows()]
    return pd.DataFrame(results).sort_values("fit_score", ascending=False).reset_index(drop=True)


def match_all_students_to_all_roles(students_df: pd.DataFrame, roles_df: pd.DataFrame) -> pd.DataFrame:
    """Full matrix: every student x every role. Used to build the dashboard summary stats."""
    all_results = []
    for _, student in students_df.iterrows():
        all_results.append(match_student_to_all_roles(student, roles_df))
    return pd.concat(all_results, ignore_index=True)


if __name__ == "__main__":
    students = pd.read_csv(os.path.join(DATA_DIR, "students.csv"))
    roles = pd.read_csv(os.path.join(DATA_DIR, "industry_roles.csv"))

    # quick sanity check: match first student against all roles
    result = match_student_to_all_roles(students.iloc[0].to_dict(), roles)
    print(result[["job_role", "fit_score", "recommendation", "missing_required_skills"]])

    # build full matrix and save for dashboard
    full_matrix = match_all_students_to_all_roles(students, roles)
    full_matrix.to_csv(os.path.join(DATA_DIR, "match_results.csv"), index=False)
    print(f"\nSaved full match matrix ({len(full_matrix)} rows) -> data/match_results.csv")
