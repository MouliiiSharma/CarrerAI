# skillgap/src/github_scraper.py
"""
GitHub Repository Scraper — CareerAI
--------------------------------------
Scrapes a candidate's public GitHub profile to verify real project skills.
Reads: repo languages, topics, README text, and dependency manifest files
       (requirements.txt, package.json, Pipfile, pom.xml, build.gradle).

Requires: requests  (already in requirements.txt)

Environment variable (optional):
    GITHUB_TOKEN — Personal Access Token for higher rate-limits (5000 req/hr)
                   Without a token: 60 unauthenticated requests/hr (enough for demo)
"""

from __future__ import annotations

import os
import re
import json
import base64
from typing import List, Dict, Any, Optional

try:
    import requests
    _REQUESTS_AVAILABLE = True
except ImportError:
    _REQUESTS_AVAILABLE = False


# ── GitHub API base ────────────────────────────────────────────────────────────
_API_BASE = "https://api.github.com"

# Optional token (read from env; works fine without one for demos)
_TOKEN = os.getenv("GITHUB_TOKEN", "")
_HEADERS = {
    "Accept": "application/vnd.github.v3+json",
    **({"Authorization": f"token {_TOKEN}"} if _TOKEN else {}),
}

# ── Tech-keyword → Canonical Skill name mapping ───────────────────────────────
# Used when scanning README and dependency files for skill evidence.
_KEYWORD_SKILL_MAP: Dict[str, str] = {
    # Languages
    "python": "Python",
    "javascript": "JavaScript",
    "typescript": "TypeScript",
    "java": "Java",
    "kotlin": "Kotlin",
    "dart": "Flutter",
    "go": "Go",
    "rust": "Rust",
    "c++": "C++",
    "c#": "C#",
    "ruby": "Ruby",
    "php": "PHP",
    "scala": "Scala",
    "swift": "Swift",
    "r": "R",
    # ML / AI
    "tensorflow": "TensorFlow",
    "pytorch": "PyTorch",
    "scikit-learn": "Scikit-learn",
    "scikit_learn": "Scikit-learn",
    "keras": "Keras",
    "xgboost": "XGBoost",
    "lightgbm": "LightGBM",
    "huggingface": "Hugging Face Transformers",
    "transformers": "Hugging Face Transformers",
    "openai": "OpenAI API",
    "langchain": "LangChain",
    "sentence-transformers": "Sentence-BERT",
    "spacy": "spaCy",
    "nltk": "NLTK",
    "pandas": "Pandas",
    "numpy": "NumPy",
    "matplotlib": "Matplotlib",
    "seaborn": "Seaborn",
    "plotly": "Plotly",
    # Web
    "react": "React",
    "vue": "Vue.js",
    "angular": "Angular",
    "nextjs": "Next.js",
    "next.js": "Next.js",
    "nodejs": "Node.js",
    "node.js": "Node.js",
    "express": "Express.js",
    "fastapi": "FastAPI",
    "flask": "Flask",
    "django": "Django",
    "spring": "Spring Boot",
    "springboot": "Spring Boot",
    "graphql": "GraphQL",
    "rest api": "REST API",
    # Databases
    "postgresql": "PostgreSQL",
    "mysql": "MySQL",
    "mongodb": "MongoDB",
    "redis": "Redis",
    "sqlite": "SQLite",
    "cassandra": "Cassandra",
    "elasticsearch": "Elasticsearch",
    "neo4j": "Neo4j",
    # Cloud & DevOps
    "docker": "Docker",
    "kubernetes": "Kubernetes",
    "aws": "AWS",
    "amazon": "AWS",
    "gcp": "Google Cloud",
    "google cloud": "Google Cloud",
    "azure": "Microsoft Azure",
    "terraform": "Terraform",
    "ansible": "Ansible",
    "jenkins": "Jenkins",
    "github actions": "GitHub Actions",
    "ci/cd": "CI/CD",
    "helm": "Helm",
    # Mobile
    "flutter": "Flutter",
    "android": "Android",
    "ios": "iOS",
    "react native": "React Native",
    # Data Engineering
    "spark": "Apache Spark",
    "kafka": "Apache Kafka",
    "airflow": "Apache Airflow",
    "dbt": "dbt",
    "hadoop": "Hadoop",
    # Tools & Practices
    "git": "Git",
    "linux": "Linux",
    "bash": "Bash",
    "graphql": "GraphQL",
    "jwt": "JWT",
    "oauth": "OAuth",
    "pdfplumber": "pdfplumber",
    "tesseract": "Tesseract OCR",
}

# ── GitHub language → Canonical Skill mapping ─────────────────────────────────
_LANGUAGE_SKILL_MAP: Dict[str, str] = {
    "Python": "Python",
    "JavaScript": "JavaScript",
    "TypeScript": "TypeScript",
    "Java": "Java",
    "Kotlin": "Kotlin",
    "Dart": "Flutter",
    "Go": "Go",
    "Rust": "Rust",
    "C++": "C++",
    "C#": "C#",
    "Ruby": "Ruby",
    "PHP": "PHP",
    "Scala": "Scala",
    "Swift": "Swift",
    "Shell": "Bash",
    "HCL": "Terraform",
    "Dockerfile": "Docker",
    "HTML": "HTML",
    "CSS": "CSS",
    "YAML": "CI/CD",
    "Jupyter Notebook": "Python",
    "R": "R",
}


# ═══════════════════════════════════════════════════════════════════════════════
# PUBLIC INTERFACE
# ═══════════════════════════════════════════════════════════════════════════════

def scrape_github_profile(github_username: str) -> Dict[str, Any]:
    """
    Main entry point. Given a GitHub username (or full URL), returns:
    {
        "username": str,
        "verified_skills": list[str],   <- deduplicated canonical skill names
        "top_languages": list[str],
        "total_repos": int,
        "repositories": list[dict],     <- summary of each repo
        "error": str | None,
    }
    """
    if not _REQUESTS_AVAILABLE:
        return _error_result("requests library not installed.", github_username)

    # Allow full URLs like https://github.com/username
    username = _parse_username(github_username)
    if not username:
        return _error_result("Invalid GitHub username or URL.", github_username)

    # 1. Verify user exists
    user_data = _api_get(f"/users/{username}")
    if user_data is None:
        return _error_result(
            f"GitHub user '{username}' not found or API rate limit reached.", username
        )

    # 2. Fetch up to 15 most recently updated public repos
    repos = _api_get(f"/users/{username}/repos",
                     params={"sort": "updated", "per_page": 15, "type": "public"})
    if repos is None:
        repos = []

    verified_skills: set[str] = set()
    language_counts: Dict[str, int] = {}
    repo_summaries: List[Dict] = []

    for repo in repos:
        if repo.get("fork"):
            continue  # skip forked repos — they don't reflect original work

        repo_name = repo.get("name", "")
        repo_desc = repo.get("description") or ""
        repo_topics = repo.get("topics", [])
        primary_lang = repo.get("language") or ""

        # a. Count language usage
        if primary_lang:
            language_counts[primary_lang] = language_counts.get(primary_lang, 0) + 1

        # b. Detect skills from primary language
        if primary_lang in _LANGUAGE_SKILL_MAP:
            verified_skills.add(_LANGUAGE_SKILL_MAP[primary_lang])

        # c. Detect skills from topic tags
        for topic in repo_topics:
            skill = _keyword_to_skill(topic)
            if skill:
                verified_skills.add(skill)

        # d. Scan README for technology keywords
        readme_text = _fetch_readme(username, repo_name)
        if readme_text:
            skills_from_readme = _extract_skills_from_text(readme_text)
            verified_skills.update(skills_from_readme)

        # e. Scan dependency manifests
        dep_skills = _extract_skills_from_dependencies(username, repo_name)
        verified_skills.update(dep_skills)

        repo_summaries.append({
            "name": repo_name,
            "description": repo_desc[:120] if repo_desc else "",
            "language": primary_lang,
            "topics": repo_topics,
            "stars": repo.get("stargazers_count", 0),
            "url": repo.get("html_url", ""),
        })

    # Sort languages by usage count
    top_languages = sorted(language_counts, key=language_counts.get, reverse=True)[:5]

    return {
        "username": username,
        "verified_skills": sorted(verified_skills),
        "top_languages": top_languages,
        "total_repos": len(repo_summaries),
        "repositories": repo_summaries,
        "error": None,
    }


# ═══════════════════════════════════════════════════════════════════════════════
# INTERNAL HELPERS
# ═══════════════════════════════════════════════════════════════════════════════

def _parse_username(raw: str) -> str:
    """Extracts a bare GitHub username from a URL or returns the raw value."""
    raw = raw.strip().rstrip("/")
    if "github.com/" in raw:
        # e.g. https://github.com/username  or  github.com/username
        parts = raw.split("github.com/")
        raw = parts[-1].split("/")[0]
    return raw


def _api_get(path: str, params: Optional[Dict] = None) -> Optional[Any]:
    """Makes a GET request to the GitHub REST API. Returns parsed JSON or None on failure."""
    url = f"{_API_BASE}{path}"
    try:
        resp = requests.get(url, headers=_HEADERS, params=params, timeout=8)
        if resp.status_code == 200:
            return resp.json()
        elif resp.status_code == 404:
            print(f"[GitHub] 404 Not found: {url}")
        elif resp.status_code == 403:
            print(f"[GitHub] 403 Rate limit or forbidden: {url}")
        else:
            print(f"[GitHub] {resp.status_code} for {url}")
        return None
    except Exception as e:
        print(f"[GitHub] Request failed for {url}: {e}")
        return None


def _fetch_readme(username: str, repo_name: str) -> Optional[str]:
    """Fetches and decodes the README content for a repository."""
    data = _api_get(f"/repos/{username}/{repo_name}/readme")
    if data and data.get("encoding") == "base64":
        try:
            return base64.b64decode(data["content"]).decode("utf-8", errors="ignore")
        except Exception:
            pass
    return None


def _extract_skills_from_text(text: str) -> set:
    """Scans raw text (README, descriptions) for known technology keywords."""
    skills: set[str] = set()
    text_lower = text.lower()
    for keyword, canonical in _KEYWORD_SKILL_MAP.items():
        # Use word-boundary-aware check for short keywords to avoid false positives
        if len(keyword) <= 2:
            if re.search(rf'\b{re.escape(keyword)}\b', text_lower):
                skills.add(canonical)
        else:
            if keyword in text_lower:
                skills.add(canonical)
    return skills


def _extract_skills_from_dependencies(username: str, repo_name: str) -> set:
    """
    Checks known dependency manifest files in the repo root and extracts skills.
    Supports: requirements.txt, package.json, Pipfile, pom.xml, build.gradle
    """
    skills: set[str] = set()

    manifest_files = [
        "requirements.txt",
        "Pipfile",
        "package.json",
        "pom.xml",
        "build.gradle",
        "Cargo.toml",
        "go.mod",
    ]

    for filename in manifest_files:
        data = _api_get(f"/repos/{username}/{repo_name}/contents/{filename}")
        if data and data.get("encoding") == "base64":
            try:
                content = base64.b64decode(data["content"]).decode("utf-8", errors="ignore")
                # For package.json parse the dependencies block
                if filename == "package.json":
                    skills.update(_parse_package_json(content))
                else:
                    skills.update(_extract_skills_from_text(content))
            except Exception:
                pass

    return skills


def _parse_package_json(content: str) -> set:
    """Parses package.json and maps dependency names to skills."""
    skills: set[str] = set()
    try:
        data = json.loads(content)
        all_deps = {
            **data.get("dependencies", {}),
            **data.get("devDependencies", {}),
        }
        for dep_name in all_deps:
            skill = _keyword_to_skill(dep_name.lower())
            if skill:
                skills.add(skill)
    except json.JSONDecodeError:
        pass
    return skills


def _keyword_to_skill(keyword: str) -> Optional[str]:
    """Looks up a keyword in the mapping table and returns the canonical skill name."""
    keyword_lower = keyword.lower().replace("-", " ").replace("_", " ")
    return _KEYWORD_SKILL_MAP.get(keyword_lower) or _KEYWORD_SKILL_MAP.get(keyword.lower())


def _error_result(message: str, username: str = "") -> Dict[str, Any]:
    return {
        "username": username,
        "verified_skills": [],
        "top_languages": [],
        "total_repos": 0,
        "repositories": [],
        "error": message,
    }
