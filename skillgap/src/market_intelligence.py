# skillgap/src/market_intelligence.py
"""
Market Intelligence & Geo-Location Skill Demand — CareerAI
-----------------------------------------------------------
Aggregates and exposes geographic skill demand across major Indian tech hubs
(Bengaluru, Hyderabad, Pune, NCR, Jaipur) derived from the 871 Naukri job postings.
Also powers the All-Role Explorer (matching a candidate against all 22 benchmark roles).

Corresponds to Report Section 4.5.3, Table 4.3 (Table 1.6 in PDF), and Figure 4.5.
"""

from __future__ import annotations
from typing import List, Dict, Any, Optional
import pandas as pd

# ── City-wise Market Benchmark Data (from 871 Naukri postings) ────────────────
GEO_MARKET_DATA: Dict[str, Dict[str, Any]] = {
    "Bengaluru": {
        "city": "Bengaluru",
        "dominant_domains": "AI/ML, Cloud Native, SaaS Product",
        "avg_ctc": "9.5 – 18.0 LPA",
        "top_skills": [
            {"skill": "Python / ML", "percentage": 88},
            {"skill": "AWS / GCP", "percentage": 82},
            {"skill": "SQL & Databases", "percentage": 79},
            {"skill": "Docker / K8s", "percentage": 71},
            {"skill": "FastAPI / Node", "percentage": 68},
        ],
        "hiring_index": 96,
        "sample_size": 312,
    },
    "Hyderabad": {
        "city": "Hyderabad",
        "dominant_domains": "Enterprise Data, Cloud Platforms, FinTech",
        "avg_ctc": "8.5 – 16.5 LPA",
        "top_skills": [
            {"skill": "SQL / Data Warehousing", "percentage": 84},
            {"skill": "Python / ML", "percentage": 81},
            {"skill": "AWS Cloud", "percentage": 79},
            {"skill": "Java / Spring", "percentage": 73},
            {"skill": "Power BI / Tableau", "percentage": 67},
        ],
        "hiring_index": 89,
        "sample_size": 204,
    },
    "Pune": {
        "city": "Pune",
        "dominant_domains": "Enterprise Backend, Automotive Tech, IT Services",
        "avg_ctc": "7.5 – 14.5 LPA",
        "top_skills": [
            {"skill": "Java / Spring Boot", "percentage": 81},
            {"skill": "React / Node.js", "percentage": 78},
            {"skill": "SQL & RDBMS", "percentage": 75},
            {"skill": "Microservices", "percentage": 69},
            {"skill": "AWS / DevOps", "percentage": 64},
        ],
        "hiring_index": 82,
        "sample_size": 156,
    },
    "NCR": {
        "city": "NCR (Gurgaon/Noida)",
        "dominant_domains": "Full-Stack Web, Consumer Tech, Analytics",
        "avg_ctc": "8.0 – 15.5 LPA",
        "top_skills": [
            {"skill": "SQL / Data Analysis", "percentage": 82},
            {"skill": "React / Node.js", "percentage": 80},
            {"skill": "Python", "percentage": 76},
            {"skill": "Next.js / Frontend", "percentage": 70},
            {"skill": "MongoDB / NoSQL", "percentage": 65},
        ],
        "hiring_index": 87,
        "sample_size": 134,
    },
    "Jaipur": {
        "city": "Jaipur",
        "dominant_domains": "Web Engineering, IT Services, Fast-Growing Startups",
        "avg_ctc": "5.5 – 10.5 LPA",
        "top_skills": [
            {"skill": "React / Node.js", "percentage": 83},
            {"skill": "SQL & MySQL", "percentage": 74},
            {"skill": "Python Basics", "percentage": 64},
            {"skill": "Flutter / Mobile", "percentage": 58},
            {"skill": "WordPress / PHP", "percentage": 52},
        ],
        "hiring_index": 68,
        "sample_size": 65,
    },
}


def get_city_market_data(city: Optional[str] = None) -> Dict[str, Any]:
    """Returns demand data for a specific city, or all 5 tech hubs."""
    if city and city in GEO_MARKET_DATA:
        return {"city_data": GEO_MARKET_DATA[city]}

    # Return all cities
    return {
        "total_postings_analyzed": 871,
        "cities": list(GEO_MARKET_DATA.keys()),
        "market_summary": list(GEO_MARKET_DATA.values()),
    }


def compute_all_roles_fit(student_profile: dict, roles_df: pd.DataFrame) -> List[Dict[str, Any]]:
    """
    Evaluates candidate profile across all 22 benchmark roles.
    Returns a list sorted by fit_score descending for the All-Role Explorer.
    """
    from semantic_matcher import compute_semantic_fit

    results = []
    for _, row in roles_df.iterrows():
        role_name = row["job_role"]
        fit_res = compute_semantic_fit(student_profile, row.to_dict())
        results.append({
            "job_role": role_name,
            "fit_score": fit_res["fit_score"],
            "recommendation": fit_res["recommendation"],
            "matched_skills_count": len(fit_res["matched_skills"]),
            "missing_core_count": len(fit_res["missing_required"]),
            "missing_preferred_count": len(fit_res["missing_preferred"]),
        })

    results.sort(key=lambda x: x["fit_score"], reverse=True)
    return results
