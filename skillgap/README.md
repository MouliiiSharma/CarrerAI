# AI Skill-Gap Recommendation System — How It Works

## What this does
A student uploads their resume → the system reads it and extracts their skills,
projects, and experience → the student picks a job role from a dropdown → the
system instantly shows a Fit Score, a Yes/No recommendation, and exactly which
skills are missing for that role — "Industry vs. Student, difference in Skills."

## The pipeline, step by step

### 1. Industry data (real, scraped from Naukri.com)
- `src/naukri_scraper.py` — scrapes live job postings from Naukri.com across
  **22 roles** spanning Data Science/AI (Data Scientist, ML Engineer, Data
  Analyst, Data Engineer, NLP Engineer, Computer Vision Engineer, AI Engineer,
  Deep Learning Engineer) and general CS (Web Dev, Cloud, DevOps, Testing,
  Product/Design, Cybersecurity, etc). Collected **871 real postings**.
- `src/aggregate_industry_data.py` — Naukri doesn't label skills as "required"
  vs "preferred," so we derived it: a skill appearing in **25%+ of postings**
  for a role is marked *required* (expected almost everywhere); anything
  mentioned less often is *preferred* (nice-to-have). Job-title-like noise
  (e.g. "backend developer" showing up as a "skill") is filtered out.
- Output: `data/industry_roles.csv` — one row per role, with required +
  preferred skills.

### 2. Student data — read live from an uploaded resume (no fake data)
- `src/resume_parser.py` — when a student uploads their resume PDF in the
  dashboard, this extracts:
  - **Name** (first line of the resume)
  - **Skills** (checked against the exact skill vocabulary built from
    `industry_roles.csv`, so it's consistent with what the matcher compares)
  - **Projects** (text under a "Projects" heading)
  - **Experience** (from phrases like "1.5 years experience" or date ranges
    like "2022–2024")
- No student data is stored in a CSV — it's parsed fresh every time someone
  uploads a resume.

### 3. Matching engine
- `src/matcher.py` — for the parsed student + a chosen job role:
  - Compares the student's skills against the role's required + preferred
    skills
  - Computes a **Fit Score** (0–100%): required skills matched count for 70%
    of the score, preferred skills matched count for 30%
  - If Fit Score ≥ 60%, recommendation = **Yes**, otherwise **No**
  - Lists the exact missing required and preferred skills

### 4. Dashboard (Streamlit)
- `dashboard/app.py` — three simple steps on one page:
  1. Upload resume (PDF)
  2. Pick a job role from a dropdown (all 22 roles)
  3. See Fit Score, Yes/No, and missing skills instantly
  - An expandable section also shows all 22 roles ranked by fit for that
    student, in case they want to see their best options beyond the one they
    picked.

## Design decisions made (for discussion / confirmation)
1. **Required vs preferred weighting**: currently 70% required / 30%
   preferred in the fit score. Adjustable in `matcher.py`.
2. **Fit threshold for Yes/No**: currently 60%. Adjustable in `matcher.py`.
3. **Required/preferred split methodology**: skill in ≥25% of a role's
   postings = required. Adjustable in `aggregate_industry_data.py`.
4. **Scope scraped**: 22 roles (Data Science + general CS), ~40 postings
   each. Can expand further by editing `ROLE_KEYWORDS` in
   `naukri_scraper.py`.
5. **Single-role vs best-matching-role recommendation**: the dashboard
   supports both — direct lookup for the picked role, and a ranked list of
   all roles in the expander.

## How to run it