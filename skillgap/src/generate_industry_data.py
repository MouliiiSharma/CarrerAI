"""
Step 2: Industry benchmark dataset
-----------------------------------
Generates data/industry_roles.csv — job roles with required + preferred skills.
This is a REALISTIC SEED dataset modeled on what you'd typically get by scraping
Naukri.com. Swap this out later with naukri_scraper.py once that's ready —
downstream code only depends on the CSV schema below, nothing else changes.

Schema:
    job_role, required_skills, preferred_skills, domain
"""

import os
import pandas as pd

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(SCRIPT_DIR, "..", "data")

ROLES = [
    {
        "job_role": "Data Scientist",
        "domain": "Data Science",
        "required_skills": "Python, SQL, Machine Learning, Statistics, Pandas, Scikit-learn",
        "preferred_skills": "Deep Learning, NLP, Docker, AWS, Tableau",
    },
    {
        "job_role": "Machine Learning Engineer",
        "domain": "ML",
        "required_skills": "Python, Machine Learning, Deep Learning, TensorFlow, PyTorch, SQL",
        "preferred_skills": "MLOps, Docker, Kubernetes, AWS, FastAPI",
    },
    {
        "job_role": "Data Analyst",
        "domain": "Data Science",
        "required_skills": "SQL, Excel, Power BI, Python, Statistics",
        "preferred_skills": "Tableau, R, A/B Testing",
    },
    {
        "job_role": "Frontend Developer",
        "domain": "Web Dev",
        "required_skills": "HTML, CSS, JavaScript, React, Git",
        "preferred_skills": "TypeScript, Next.js, Tailwind CSS, Redux",
    },
    {
        "job_role": "Backend Developer",
        "domain": "Web Dev",
        "required_skills": "Python, SQL, REST APIs, Git, Django",
        "preferred_skills": "Docker, AWS, Redis, FastAPI, Microservices",
    },
    {
        "job_role": "Full Stack Developer",
        "domain": "Web Dev",
        "required_skills": "JavaScript, React, Node.js, SQL, Git, REST APIs",
        "preferred_skills": "TypeScript, MongoDB, Docker, AWS",
    },
    {
        "job_role": "NLP Engineer",
        "domain": "ML",
        "required_skills": "Python, NLP, Deep Learning, Transformers, PyTorch",
        "preferred_skills": "LangChain, LLMs, Hugging Face, Docker",
    },
    {
        "job_role": "Business Analyst",
        "domain": "Data Science",
        "required_skills": "SQL, Excel, Power BI, Communication, Statistics",
        "preferred_skills": "Python, Tableau, Agile",
    },
    {
        "job_role": "DevOps Engineer",
        "domain": "Web Dev",
        "required_skills": "Linux, Docker, Kubernetes, CI/CD, AWS",
        "preferred_skills": "Terraform, Ansible, Python, Jenkins",
    },
    {
        "job_role": "Computer Vision Engineer",
        "domain": "ML",
        "required_skills": "Python, OpenCV, Deep Learning, PyTorch, CNN",
        "preferred_skills": "YOLO, Docker, AWS, Edge Deployment",
    },
]

if __name__ == "__main__":
    df = pd.DataFrame(ROLES)
    os.makedirs(DATA_DIR, exist_ok=True)
    out_path = os.path.join(DATA_DIR, "industry_roles.csv")
    df.to_csv(out_path, index=False)
    print(f"Saved {len(df)} roles -> {out_path}")
    print(df.head())
