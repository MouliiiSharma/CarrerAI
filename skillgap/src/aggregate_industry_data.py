"""
aggregate_industry_data.py
----------------------------
Takes data/raw_naukri_postings.csv (one row per job posting, from naukri_scraper.py)
and builds data/industry_roles.csv (one row per job role, required vs preferred skills).

Methodology (defensible, explain this to your intern head):
    For each job_role, count how many postings mention each skill.
    - Skill appears in >= REQUIRED_THRESHOLD of postings for that role -> "required"
    - Skill appears in some postings but below threshold -> "preferred"
    - MIN_MENTIONS filters out one-off typos/rare skills as noise.

USAGE:
    python src/aggregate_industry_data.py
"""

import os
from collections import Counter
import pandas as pd

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(SCRIPT_DIR, "..", "data")

REQUIRED_THRESHOLD = 0.25  # skill must appear in >= 25% of a role's postings to be "required"
MIN_MENTIONS = 3           # skill must appear at least 3 times to count at all
MAX_REQUIRED = 8           # cap so a role doesn't end up with 30 "required" skills
MAX_PREFERRED = 8

# Naukri's "Key Skills" tags mix real tech skills with job-title fragments
# (e.g. "backend developer", "data scientist", "stack", "front end"). These
# aren't skills, just the role name restated -- filter them out.
NOISE_TERMS = {
    "backend", "backend developer", "backend development",
    "frontend development", "frontend developer", "front end",
    "full stack", "fullstack development", "stack",
    "data scientist", "data analyst", "data engineer", "data", "analytics",
    "devops", "machine", "web technologies", "ui development",
    "cd",  # fragment left over when "CI/CD" is also tagged as "CD" separately
    "software engineer", "software development", "software",
    "mobile app developer", "mobile developer", "mobile development", "app development",
    "cloud engineer", "cloud", "site reliability engineer", "sre",
    "cybersecurity analyst", "cybersecurity", "security",
    "qa engineer", "quality assurance", "automation test engineer", "testing",
    "product manager", "product management", "ui ux designer", "ui/ux",
    "business analyst", "nlp engineer", "computer vision engineer",
    "ai engineer", "deep learning engineer", "artificial intelligence engineer",
}


def clean_skills(skills_str: str) -> list:
    """Normalize to lowercase + strip, drop noise terms, so 'Python', 'python',
    'PYTHON ' all count as one skill and job-title fragments are excluded."""
    if pd.isna(skills_str):
        return []
    seen_in_posting = set()
    result = []
    for s in skills_str.split(","):
        norm = s.strip().lower()
        if norm and norm not in NOISE_TERMS and norm not in seen_in_posting:
            seen_in_posting.add(norm)
            result.append(norm)
    return result


def build_role_profile(postings_for_role: pd.DataFrame) -> dict:
    n_postings = len(postings_for_role)
    counter = Counter()
    display_name = {}  # normalized -> a nice display casing (title case)
    for skills_str in postings_for_role["skills"]:
        for skill in clean_skills(skills_str):
            counter[skill] += 1
            if skill not in display_name:
                display_name[skill] = skill.title()

    required, preferred = [], []
    for skill, count in counter.most_common():
        if count < MIN_MENTIONS:
            continue
        freq = count / n_postings
        label = display_name[skill]
        if freq >= REQUIRED_THRESHOLD and len(required) < MAX_REQUIRED:
            required.append(label)
        elif len(preferred) < MAX_PREFERRED:
            preferred.append(label)

    return {
        "required_skills": ", ".join(required),
        "preferred_skills": ", ".join(preferred),
        "num_postings_analyzed": n_postings,
    }


def main():
    raw_path = os.path.join(DATA_DIR, "raw_naukri_postings.csv")
    if not os.path.exists(raw_path):
        print(f"Missing {raw_path} — run naukri_scraper.py first.")
        return

    raw = pd.read_csv(raw_path)
    if raw.empty:
        print("raw_naukri_postings.csv is empty — scraper didn't collect any rows. "
              "Check selectors in naukri_scraper.py.")
        return

    rows = []
    for job_role, group in raw.groupby("job_role"):
        profile = build_role_profile(group)
        rows.append({"job_role": job_role, **profile})

        # debug: show top 10 raw skill counts so you can sanity-check the threshold
        counter = Counter()
        for skills_str in group["skills"]:
            counter.update(clean_skills(skills_str))
        print(f"\n{job_role} ({len(group)} postings) — top skills mentioned:")
        for skill, count in counter.most_common(10):
            print(f"    {skill}: {count} ({count/len(group)*100:.0f}%)")

    out_df = pd.DataFrame(rows)
    out_path = os.path.join(DATA_DIR, "industry_roles.csv")
    out_df.to_csv(out_path, index=False)
    print(f"Saved {len(out_df)} role profiles (from real Naukri data) -> {out_path}")
    print(out_df[["job_role", "num_postings_analyzed", "required_skills"]])


if __name__ == "__main__":
    main()