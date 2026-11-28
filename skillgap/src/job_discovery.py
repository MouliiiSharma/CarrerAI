# skillgap/src/job_discovery.py
"""
Job & Internship Discovery — CareerAI
--------------------------------------
When a candidate's computed fit_score > 80.0%, this module returns
curated, role-specific job and internship search links from LinkedIn Jobs,
Naukri, Internshala, and other Indian hiring platforms.

No external API calls are made at runtime — all links are pre-built
search query URLs that land directly on filtered listings, so they remain
fresh without maintenance.

Usage:
    from job_discovery import get_job_opportunities
    result = get_job_opportunities(role="Data Scientist", fit_score=84.5, city="Bengaluru")
"""

from __future__ import annotations
from typing import List, Dict, Any, Optional
from urllib.parse import quote_plus

# ── Fit score threshold ────────────────────────────────────────────────────────
JOB_UNLOCK_THRESHOLD: float = 80.0

# ── City slugs for Naukri ──────────────────────────────────────────────────────
_NAUKRI_CITY_IDS: Dict[str, str] = {
    "Bengaluru": "9",
    "Bangalore": "9",
    "Hyderabad": "48",
    "Pune": "21",
    "Mumbai": "16",
    "Delhi": "5",
    "NCR": "5",
    "Noida": "11",
    "Gurgaon": "58",
    "Chennai": "15",
    "Jaipur": "58",   # approximate — Jaipur uses Naukri's category 58
    "Kolkata": "32",
    "Remote": "",
}

# ── Role → search keyword mapping ─────────────────────────────────────────────
# Maps the 22 CareerAI benchmark roles to precise search keywords for each portal.
_ROLE_SEARCH_KEYWORDS: Dict[str, Dict[str, str]] = {
    "Data Scientist": {
        "linkedin": "Data Scientist",
        "naukri": "data+scientist",
        "internshala": "data-science",
        "indeed": "Data+Scientist",
    },
    "Machine Learning Engineer": {
        "linkedin": "Machine Learning Engineer",
        "naukri": "machine+learning+engineer",
        "internshala": "machine-learning",
        "indeed": "Machine+Learning+Engineer",
    },
    "Data Analyst": {
        "linkedin": "Data Analyst",
        "naukri": "data+analyst",
        "internshala": "data-analytics",
        "indeed": "Data+Analyst",
    },
    "Python Developer": {
        "linkedin": "Python Developer",
        "naukri": "python+developer",
        "internshala": "python",
        "indeed": "Python+Developer",
    },
    "Full Stack Developer": {
        "linkedin": "Full Stack Developer",
        "naukri": "full+stack+developer",
        "internshala": "full-stack-development",
        "indeed": "Full+Stack+Developer",
    },
    "Frontend Developer": {
        "linkedin": "Frontend Developer React",
        "naukri": "frontend+developer",
        "internshala": "frontend-development",
        "indeed": "Frontend+Developer",
    },
    "Backend Developer": {
        "linkedin": "Backend Developer",
        "naukri": "backend+developer",
        "internshala": "backend-development",
        "indeed": "Backend+Developer",
    },
    "DevOps Engineer": {
        "linkedin": "DevOps Engineer",
        "naukri": "devops+engineer",
        "internshala": "devops",
        "indeed": "DevOps+Engineer",
    },
    "Cloud Engineer": {
        "linkedin": "Cloud Engineer AWS GCP Azure",
        "naukri": "cloud+engineer",
        "internshala": "cloud-computing",
        "indeed": "Cloud+Engineer",
    },
    "Data Engineer": {
        "linkedin": "Data Engineer",
        "naukri": "data+engineer",
        "internshala": "data-engineering",
        "indeed": "Data+Engineer",
    },
    "NLP Engineer": {
        "linkedin": "NLP Engineer Natural Language Processing",
        "naukri": "nlp+engineer",
        "internshala": "nlp",
        "indeed": "NLP+Engineer",
    },
    "Computer Vision Engineer": {
        "linkedin": "Computer Vision Engineer",
        "naukri": "computer+vision+engineer",
        "internshala": "computer-vision",
        "indeed": "Computer+Vision+Engineer",
    },
    "Android Developer": {
        "linkedin": "Android Developer Kotlin",
        "naukri": "android+developer",
        "internshala": "android-app-development",
        "indeed": "Android+Developer",
    },
    "iOS Developer": {
        "linkedin": "iOS Developer Swift",
        "naukri": "ios+developer",
        "internshala": "ios-development",
        "indeed": "iOS+Developer",
    },
    "Cybersecurity Analyst": {
        "linkedin": "Cybersecurity Analyst",
        "naukri": "cybersecurity+analyst",
        "internshala": "cyber-security",
        "indeed": "Cybersecurity+Analyst",
    },
    "Blockchain Developer": {
        "linkedin": "Blockchain Developer Solidity",
        "naukri": "blockchain+developer",
        "internshala": "blockchain",
        "indeed": "Blockchain+Developer",
    },
    "Business Analyst": {
        "linkedin": "Business Analyst",
        "naukri": "business+analyst",
        "internshala": "business-analytics",
        "indeed": "Business+Analyst",
    },
    "Product Manager": {
        "linkedin": "Product Manager",
        "naukri": "product+manager",
        "internshala": "product-management",
        "indeed": "Product+Manager",
    },
    "UI/UX Designer": {
        "linkedin": "UI UX Designer Figma",
        "naukri": "ui+ux+designer",
        "internshala": "ui-ux-design",
        "indeed": "UI+UX+Designer",
    },
    "Software Engineer": {
        "linkedin": "Software Engineer",
        "naukri": "software+engineer",
        "internshala": "software-development",
        "indeed": "Software+Engineer",
    },
    "Research Scientist": {
        "linkedin": "Research Scientist AI ML",
        "naukri": "research+scientist",
        "internshala": "research",
        "indeed": "Research+Scientist",
    },
    "Big Data Engineer": {
        "linkedin": "Big Data Engineer Spark Kafka",
        "naukri": "big+data+engineer",
        "internshala": "big-data",
        "indeed": "Big+Data+Engineer",
    },
}

# Default fallback for roles not explicitly listed
_DEFAULT_KEYWORDS: Dict[str, str] = {
    "linkedin": "Software Engineer India",
    "naukri": "software+engineer",
    "internshala": "software-development",
    "indeed": "Software+Engineer",
}


# ═══════════════════════════════════════════════════════════════════════════════
# PUBLIC INTERFACE
# ═══════════════════════════════════════════════════════════════════════════════

def get_job_opportunities(
    role: str,
    fit_score: float,
    city: Optional[str] = None,
    experience_years: float = 0.0,
) -> Dict[str, Any]:
    """
    Returns:
    {
        "unlocked": bool,          # True only when fit_score >= JOB_UNLOCK_THRESHOLD
        "fit_score": float,
        "threshold": float,        # Always 80.0
        "message": str,            # Human-readable status message
        "jobs": list[dict],        # Empty if not unlocked
        "internships": list[dict], # Empty if not unlocked
    }

    Each job/internship dict:
    {
        "platform": str,     e.g. "LinkedIn Jobs"
        "title": str,        e.g. "Data Scientist Jobs – Bengaluru"
        "url": str,          direct search URL
        "type": str,         "job" | "internship"
    }
    """
    if fit_score < JOB_UNLOCK_THRESHOLD:
        gap = JOB_UNLOCK_THRESHOLD - fit_score
        return {
            "unlocked": False,
            "fit_score": round(fit_score, 2),
            "threshold": JOB_UNLOCK_THRESHOLD,
            "message": (
                f"Job discovery unlocks at {JOB_UNLOCK_THRESHOLD}% fit score. "
                f"You need {gap:.1f}% more. Follow the learning roadmap to close your skill gap."
            ),
            "jobs": [],
            "internships": [],
        }

    keywords = _ROLE_SEARCH_KEYWORDS.get(role, _DEFAULT_KEYWORDS)
    city_label = city or "India"
    naukri_city_id = _NAUKRI_CITY_IDS.get(city_label, "")

    jobs = _build_job_links(keywords, role, city_label, naukri_city_id, experience_years=experience_years)
    internships = _build_internship_links(keywords, role, city_label)

    return {
        "unlocked": True,
        "fit_score": round(fit_score, 2),
        "threshold": JOB_UNLOCK_THRESHOLD,
        "message": (
            f"🎉 Congratulations! Your {fit_score:.1f}% fit score qualifies you for "
            f"{role} opportunities. {len(jobs)} job portals and {len(internships)} "
            f"internship platforms are now unlocked."
        ),
        "jobs": jobs,
        "internships": internships,
    }


# ═══════════════════════════════════════════════════════════════════════════════
# LINK BUILDERS
# ═══════════════════════════════════════════════════════════════════════════════

def _build_job_links(
    keywords: Dict[str, str],
    role: str,
    city: str,
    naukri_city_id: str,
    experience_years: float = 0.0,
) -> List[Dict[str, str]]:
    """Builds curated job search URLs tailored to candidate experience."""
    links = []

    # ── LinkedIn Jobs ──────────────────────────────────────────────────────────
    linkedin_kw = quote_plus(keywords["linkedin"])
    linkedin_loc = quote_plus(f"{city}, India" if city != "India" else "India")
    if experience_years <= 1.0:
        linkedin_url = (
            f"https://www.linkedin.com/jobs/search/"
            f"?keywords={linkedin_kw}&location={linkedin_loc}&f_TPR=r604800&f_E=1,2"
        )
        linkedin_title = f"{role} Entry-Level & Fresher Jobs – {city}"
    else:
        linkedin_url = (
            f"https://www.linkedin.com/jobs/search/"
            f"?keywords={linkedin_kw}&location={linkedin_loc}&f_TPR=r604800"
        )
        linkedin_title = f"{role} Jobs – {city}"

    links.append({
        "platform": "LinkedIn Jobs",
        "title": linkedin_title,
        "url": linkedin_url,
        "type": "job",
        "logo": "https://content.linkedin.com/content/dam/me/business/en-us/amp/brand-site/v2/bg/LI-Bug.svg.original.svg",
    })

    # ── Naukri ─────────────────────────────────────────────────────────────────
    naukri_kw = keywords["naukri"]
    naukri_city_part = f"-in-{naukri_city_id}" if naukri_city_id else ""
    if experience_years <= 1.0:
        links.append({
            "platform": "Naukri.com",
            "title": f"{role} Entry-Level / Fresher Jobs on Naukri – {city}",
            "url": f"https://www.naukri.com/{naukri_kw.replace('+', '-')}-jobs{naukri_city_part}?experience=0",
            "type": "job",
            "logo": "https://static.naukimg.com/s/4/100/i/naukri_Logo.png",
        })
    else:
        exp_int = int(experience_years)
        links.append({
            "platform": "Naukri.com",
            "title": f"{role} Jobs ({exp_int} Yrs Exp) on Naukri – {city}",
            "url": f"https://www.naukri.com/{naukri_kw.replace('+', '-')}-jobs{naukri_city_part}?experience={exp_int}",
            "type": "job",
            "logo": "https://static.naukimg.com/s/4/100/i/naukri_Logo.png",
        })

    # ── Indeed India ───────────────────────────────────────────────────────────
    indeed_kw = quote_plus(keywords["indeed"])
    indeed_loc = quote_plus(city if city != "India" else "India")
    if experience_years <= 1.0:
        indeed_url = f"https://in.indeed.com/jobs?q={indeed_kw}+fresher&l={indeed_loc}&explvl=entry_level"
        indeed_title = f"{role} Fresher / Entry-Level on Indeed – {city}"
    else:
        indeed_url = f"https://in.indeed.com/jobs?q={indeed_kw}&l={indeed_loc}"
        indeed_title = f"{role} on Indeed – {city}"

    links.append({
        "platform": "Indeed India",
        "title": indeed_title,
        "url": indeed_url,
        "type": "job",
        "logo": "https://www.indeed.com/images/homepage/logosHomepage/logo-indeed@2x.png",
    })

    # ── Glassdoor ─────────────────────────────────────────────────────────────
    glassdoor_kw = quote_plus(keywords["linkedin"])  # reuse LinkedIn query
    links.append({
        "platform": "Glassdoor",
        "title": f"{role} on Glassdoor – India",
        "url": (
            f"https://www.glassdoor.co.in/Job/india-{glassdoor_kw.lower().replace('+', '-')}-jobs-SRCH_IL.0,5_IN115_KO6,{6+len(keywords['linkedin'])}.htm"
        ),
        "type": "job",
        "logo": "https://www.glassdoor.com/static/img/api/glassdoor_logo_80.png",
    })

    # ── Wellfound (AngelList) — Startups ──────────────────────────────────────
    wellfound_kw = quote_plus(keywords["linkedin"].lower())
    links.append({
        "platform": "Wellfound (Startups)",
        "title": f"{role} at Indian Startups – Wellfound",
        "url": f"https://wellfound.com/jobs?q={wellfound_kw}&l=India",
        "type": "job",
        "logo": "https://wellfound.com/images/icons/apple-touch-icon.png",
    })

    return links


def _build_internship_links(
    keywords: Dict[str, str],
    role: str,
    city: str,
) -> List[Dict[str, str]]:
    """Builds curated internship search URLs for Indian platforms."""
    links = []
    internshala_slug = keywords.get("internshala", "software-development")

    # ── Internshala ───────────────────────────────────────────────────────────
    links.append({
        "platform": "Internshala",
        "title": f"{role} Internships on Internshala",
        "url": f"https://internshala.com/internships/{internshala_slug}-internship/",
        "type": "internship",
        "logo": "https://internshala.com/static/images/internshala_og_logo.png",
    })

    # ── LinkedIn Internships ───────────────────────────────────────────────────
    linkedin_kw = quote_plus(keywords["linkedin"] + " Intern")
    linkedin_loc = quote_plus(f"{city}, India" if city != "India" else "India")
    links.append({
        "platform": "LinkedIn Internships",
        "title": f"{role} Internships – LinkedIn",
        "url": (
            f"https://www.linkedin.com/jobs/search/"
            f"?keywords={linkedin_kw}&location={linkedin_loc}&f_JT=I"
        ),
        "type": "internship",
        "logo": "https://content.linkedin.com/content/dam/me/business/en-us/amp/brand-site/v2/bg/LI-Bug.svg.original.svg",
    })

    # ── Naukri Freshers / Internships ─────────────────────────────────────────
    naukri_kw = keywords["naukri"]
    links.append({
        "platform": "Naukri Freshers",
        "title": f"{role} Fresher Jobs – Naukri",
        "url": f"https://www.naukri.com/{naukri_kw.replace('+', '-')}-fresher-jobs",
        "type": "internship",
        "logo": "https://static.naukimg.com/s/4/100/i/naukri_Logo.png",
    })

    # ── iimjobs (for analyst / product roles) ─────────────────────────────────
    links.append({
        "platform": "iimjobs / hirist",
        "title": f"{role} Tech Jobs – hirist.tech",
        "url": f"https://www.hirist.tech/j/{keywords['naukri'].replace('+', '-')}-jobs",
        "type": "internship",
        "logo": "https://www.hirist.tech/images/hirist-logo.png",
    })

    return links
