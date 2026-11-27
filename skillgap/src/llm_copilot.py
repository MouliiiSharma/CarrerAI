# skillgap/src/llm_copilot.py
"""
LLM Career Copilot & Advanced Resume Comparison — CareerAI
-----------------------------------------------------------
Powers:
  1. In-Depth Single Resume Critique:
     - Section-by-section breakdown (Executive Summary, Technical Keywords, Projects, Layout)
     - Concrete "Before vs. After" bullet point transformations (STAR / XYZ framework)
     - Actionable steps to cross 85%+ fit score
  2. Multi-Resume & Peer Comparison (2 to 3 resumes):
     - Head-to-Head evaluation (e.g. My Resume vs. Friend's Resume, or Version 1 vs. Version 2)
     - Declares clear winner / best fit for target role
     - Comparative matrix of strengths, weaknesses, and personalized fix roadmaps
  3. Action-Oriented Bullet Point Rewriting
  4. Multilingual generation (English & Hindi)

Model integrations:
  - Google Gemini API (GEMINI_API_KEY environment variable)
  - OpenAI-compatible API (OPENAI_API_KEY environment variable)
  - Intelligent Offline Expert Engine (runs if no API key is provided, ensuring zero demo failures)
"""

from __future__ import annotations
import os
import json
import re
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple

try:
    import requests
    _REQUESTS_AVAILABLE = True
except ImportError:
    _REQUESTS_AVAILABLE = False


# ── Automatic .env File Discovery & Loading ────────────────────────────────────
def _find_and_load_env():
    """Searches for .env files in skillgap/ and parent directories and loads variables."""
    possible_paths = [
        Path(__file__).resolve().parent.parent / ".env",          # skillgap/.env
        Path(__file__).resolve().parent.parent.parent / ".env",   # root .env
        Path.cwd() / ".env",                                      # current working dir .env
        Path.cwd() / "skillgap" / ".env",
    ]
    for p in possible_paths:
        if p.exists():
            try:
                with open(p, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if not line or line.startswith("#") or "=" not in line:
                            continue
                        k, v = line.split("=", 1)
                        k = k.strip()
                        v = v.strip().strip("'\"")
                        if k and not os.environ.get(k):
                            os.environ[k] = v
            except Exception:
                pass

_find_and_load_env()

# ── API Keys ───────────────────────────────────────────────────────────────────
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()

GEMINI_ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"


def get_gemini_api_status() -> Dict[str, Any]:
    """Returns current Gemini API key status without exposing the full key."""
    global GEMINI_API_KEY
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", GEMINI_API_KEY).strip()
    if not GEMINI_API_KEY:
        return {
            "configured": False,
            "masked": "",
            "message": "No API key configured. Running with Offline Expert Heuristic Engine.",
        }
    masked = GEMINI_API_KEY[:6] + "..." + GEMINI_API_KEY[-4:] if len(GEMINI_API_KEY) > 10 else "***"
    return {
        "configured": True,
        "masked": masked,
        "message": f"Gemini API key active ({masked}).",
    }


def test_gemini_api_key(key: str) -> Tuple[bool, str]:
    """Tests a Gemini API key with a minimal prompt using model auto-discovery."""
    if not key or not _REQUESTS_AVAILABLE:
        return False, "Requests library not available or key empty."

    clean_key = key.strip()
    payload = {
        "contents": [{"parts": [{"text": "Reply with 'OK'"}]}],
        "generationConfig": {"maxOutputTokens": 10}
    }
    headers = {"Content-Type": "application/json"}

    # Try discovered model first
    discovered = _discover_working_model(clean_key)
    candidates = [discovered] if discovered else []
    candidates.extend([ep for ep in CANDIDATE_GEMINI_ENDPOINTS if ep != discovered])

    last_error = "Unknown error"
    for endpoint in candidates:
        try:
            url = f"{endpoint}?key={clean_key}"
            resp = requests.post(url, headers=headers, json=payload, timeout=10)
            if resp.status_code == 200:
                global _CACHED_WORKING_ENDPOINT
                _CACHED_WORKING_ENDPOINT = endpoint
                return True, f"API key verified successfully on {endpoint.split('/')[-1]}!"
            else:
                try:
                    err_data = resp.json()
                    last_error = err_data.get("error", {}).get("message", resp.text[:100])
                except Exception:
                    last_error = resp.text[:100]
        except Exception as e:
            last_error = str(e)

    return False, f"Google Gemini returned: {last_error}"


def set_gemini_api_key(key: str, persist: bool = True) -> Tuple[bool, str]:
    """Updates active Gemini API key and optionally persists it to skillgap/.env."""
    global GEMINI_API_KEY
    clean_key = key.strip()
    if not clean_key:
        return False, "Key cannot be empty."

    # Test key
    valid, msg = test_gemini_api_key(clean_key)
    if not valid:
        return False, msg

    GEMINI_API_KEY = clean_key
    os.environ["GEMINI_API_KEY"] = clean_key

    if persist:
        env_path = Path(__file__).resolve().parent.parent / ".env"
        try:
            lines = []
            if env_path.exists():
                with open(env_path, "r", encoding="utf-8") as f:
                    lines = [l for l in f.readlines() if not l.strip().startswith("GEMINI_API_KEY=")]
            lines.append(f"GEMINI_API_KEY={clean_key}\n")
            with open(env_path, "w", encoding="utf-8") as f:
                f.writelines(lines)
        except Exception as e:
            print(f"[Warning] Could not persist API key to .env: {e}")

    return True, "API key successfully saved and verified with Gemini!"


# ═══════════════════════════════════════════════════════════════════════════════
# 1. CORE LLM QUERY WRAPPER
# ═══════════════════════════════════════════════════════════════════════════════

# ── Dynamic Model Discovery & Working Endpoint Cache ───────────────────────────
_CACHED_WORKING_ENDPOINT: Optional[str] = None

CANDIDATE_GEMINI_ENDPOINTS = [
    "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent",
    "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash-latest:generateContent",
    "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent",
    "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-pro:generateContent",
    "https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent",
    "https://generativelanguage.googleapis.com/v1/models/gemini-1.5-flash:generateContent",
    "https://generativelanguage.googleapis.com/v1/models/gemini-pro:generateContent",
]


def _get_active_api_key() -> str:
    """Gets GEMINI_API_KEY from environment or .env file dynamically."""
    global GEMINI_API_KEY
    key = os.getenv("GEMINI_API_KEY", GEMINI_API_KEY).strip()
    if not key:
        _find_and_load_env()
        key = os.getenv("GEMINI_API_KEY", "").strip()
        GEMINI_API_KEY = key
    return key


def _discover_working_model(api_key: str) -> Optional[str]:
    """Queries Google Gemini ListModels to find which model is supported by this API key."""
    if not _REQUESTS_AVAILABLE or not api_key:
        return None

    # 1. Try to list available models for this specific key
    for api_ver in ["v1beta", "v1"]:
        try:
            list_url = f"https://generativelanguage.googleapis.com/{api_ver}/models?key={api_key}"
            r = requests.get(list_url, timeout=6)
            if r.status_code == 200:
                models_data = r.json().get("models", [])
                # Find models that support generateContent
                suitable = []
                for m in models_data:
                    name = m.get("name", "")
                    methods = m.get("supportedGenerationMethods", [])
                    if "generateContent" in methods:
                        suitable.append(name)

                # Prioritize flash -> pro -> others
                for pref in ["flash", "pro", "gemini"]:
                    for mname in suitable:
                        if pref in mname.lower():
                            # e.g. name = "models/gemini-1.5-flash"
                            endpoint = f"https://generativelanguage.googleapis.com/{api_ver}/{mname}:generateContent"
                            return endpoint
                if suitable:
                    return f"https://generativelanguage.googleapis.com/{api_ver}/{suitable[0]}:generateContent"
        except Exception:
            pass

    return None


def _call_gemini_api(prompt: str) -> Optional[str]:
    """
    Calls Google Gemini REST API with intelligent endpoint auto-discovery.
    Resolves 404 model errors automatically across v1beta and v1 model variants.
    """
    global _CACHED_WORKING_ENDPOINT
    api_key = _get_active_api_key()
    if not api_key or not _REQUESTS_AVAILABLE:
        return None

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.4,
            "maxOutputTokens": 2048,
        }
    }
    headers = {"Content-Type": "application/json"}

    # 1. If we already found a working endpoint for this key, use it
    if _CACHED_WORKING_ENDPOINT:
        try:
            url = f"{_CACHED_WORKING_ENDPOINT}?key={api_key}"
            resp = requests.post(url, headers=headers, json=payload, timeout=25)
            if resp.status_code == 200:
                data = resp.json()
                candidates = data.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    if parts:
                        return parts[0].get("text", "").strip()
            # If cached endpoint failed with 404, reset and re-discover
            if resp.status_code == 404:
                _CACHED_WORKING_ENDPOINT = None
        except Exception:
            pass

    # 2. Discover available model from ListModels API
    discovered = _discover_working_model(api_key)
    endpoints_to_try = []
    if discovered:
        endpoints_to_try.append(discovered)
    endpoints_to_try.extend([ep for ep in CANDIDATE_GEMINI_ENDPOINTS if ep != discovered])

    # 3. Iterate through candidates until one succeeds
    for endpoint in endpoints_to_try:
        try:
            url = f"{endpoint}?key={api_key}"
            resp = requests.post(url, headers=headers, json=payload, timeout=20)
            if resp.status_code == 200:
                data = resp.json()
                candidates = data.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    if parts:
                        _CACHED_WORKING_ENDPOINT = endpoint
                        print(f"[Gemini API] Connected successfully using: {endpoint.split('/')[-1]}")
                        return parts[0].get("text", "").strip()
            elif resp.status_code != 404:
                # If 400 (bad prompt) or 403 (invalid key), log error
                print(f"[Gemini API] Error {resp.status_code} on {endpoint.split('/')[-1]}: {resp.text[:160]}")
        except Exception as e:
            print(f"[Gemini API] Attempt failed for {endpoint}: {e}")

    return None


def _call_openai_api(prompt: str) -> Optional[str]:
    """Fallback to OpenAI API if OPENAI_API_KEY is configured."""
    if not OPENAI_API_KEY or not _REQUESTS_AVAILABLE:
        return None

    url = "https://api.openai.com/v1/chat/completions"
    payload = {
        "model": "gpt-4o-mini",
        "messages": [
            {"role": "system", "content": "You are CareerAI Copilot, an elite technical recruiter and resume strategist."},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.4,
        "max_tokens": 2048,
    }
    headers = {
        "Authorization": f"Bearer {OPENAI_API_KEY}",
        "Content-Type": "application/json",
    }

    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=20)
        if resp.status_code == 200:
            data = resp.json()
            return data["choices"][0]["message"]["content"].strip()
    except Exception as e:
        print(f"[OpenAI API] Request failed: {e}")
    return None


def _call_llm(prompt: str) -> Optional[str]:
    """Tries Gemini first, then OpenAI."""
    res = _call_gemini_api(prompt)
    if res:
        return res
    return _call_openai_api(prompt)


# ═══════════════════════════════════════════════════════════════════════════════
# 2. IN-DEPTH SINGLE RESUME CRITIQUE & IMPROVEMENT ENGINE
# ═══════════════════════════════════════════════════════════════════════════════

def generate_deep_resume_critique(
    student_profile: Dict[str, Any],
    fit_result: Dict[str, Any],
    ats_result: Dict[str, Any],
    target_role: str,
    lang: str = "en",
) -> Dict[str, Any]:
    """
    Generates a deep, non-vague, section-by-section critique of a candidate's resume,
    identifying exact weaknesses and providing concrete before-vs-after bullet points.
    """
    candidate_name = student_profile.get("student_name", "Candidate")
    fit_score = float(fit_result.get("fit_score", 0.0))
    ats_score = int(ats_result.get("ats_score", 0))
    matched_skills = fit_result.get("matched_skills", [])
    missing_required = fit_result.get("missing_required", [])
    missing_preferred = fit_result.get("missing_preferred", [])
    raw_projects = student_profile.get("projects", "")

    # Construct Prompt for LLM
    is_hindi = (lang == "hi")
    prompt = f"""
You are an expert technical hiring manager and ATS optimization specialist evaluating a candidate for the role of '{target_role}'.
Candidate Name: {candidate_name}
Target Role: {target_role}
Current Fit Score: {fit_score}% (Target: >85%)
Current ATS Readiness Score: {ats_score}/100
Matched Technical Skills: {', '.join(matched_skills) if matched_skills else 'None'}
Missing Core Required Skills: {', '.join(missing_required) if missing_required else 'None'}
Missing Preferred Skills: {', '.join(missing_preferred) if missing_preferred else 'None'}
Raw Projects & Experience extracted: {raw_projects}

Provide a deep, rigorous, and highly actionable critique. Do NOT give vague advice like "add more keywords" or "improve formatting".
{"Respond in Hindi (हिन्दी) with technical terms preserved." if is_hindi else "Respond in English."}

Return a valid JSON object strictly matching this schema (no markdown fences, just pure JSON):
{{
  "executive_summary": "2-3 sentences diagnosing the exact current standing and the primary bottleneck holding the candidate back.",
  "strengths": ["3 specific, concrete strong points of this resume for this role"],
  "critical_weaknesses": ["3 specific, critical weaknesses penalizing their score"],
  "missing_keywords_to_add": ["5 specific industry tools/libraries they must weave into their experience"],
  "bullet_transformations": [
    {{
      "section": "Project / Experience",
      "original_weak": "A weak, passive bullet point typical of this resume or inspired by their project",
      "improved_strong": "An improved version using the Google XYZ or STAR formula (Accomplished [X] as measured by [Y], by doing [Z])",
      "reason": "Why this change satisfies ATS and technical recruiters"
    }},
    {{
      "section": "Project / Experience",
      "original_weak": "Another weak statement",
      "improved_strong": "Impact-driven metric statement",
      "reason": "Why this change matters"
    }}
  ],
  "section_by_section_feedback": {{
    "summary": "Specific advice on professional headline/summary",
    "skills": "Specific advice on how to organize technical competencies",
    "projects": "Specific advice on project documentation and architecture mentions",
    "layout_ats": "Specific layout advice (columns, font hygiene, headings)"
  }},
  "action_plan_to_reach_85_plus": [
    "Step 1: Specific immediate fix",
    "Step 2: Specific project addition",
    "Step 3: Specific certification or keyword integration"
  ]
}}
"""
    llm_output = _call_llm(prompt)
    if llm_output:
        try:
            # Clean possible markdown code fences
            cleaned = re.sub(r"^```json\s*", "", llm_output.strip())
            cleaned = re.sub(r"\s*```$", "", cleaned.strip())
            parsed = json.loads(cleaned)
            parsed["source"] = "Gemini LLM Copilot"
            return parsed
        except Exception as json_err:
            print(f"[LLM Copilot] JSON parse error: {json_err}. Using expert fallback.")

    # ── Intelligent Offline Fallback Engine ──
    return _generate_expert_offline_critique(
        candidate_name, target_role, fit_score, ats_score, matched_skills, missing_required, missing_preferred, is_hindi
    )


def _generate_expert_offline_critique(
    candidate_name: str,
    target_role: str,
    fit_score: float,
    ats_score: int,
    matched_skills: List[str],
    missing_required: List[str],
    missing_preferred: List[str],
    is_hindi: bool = False,
) -> Dict[str, Any]:
    """Rule-based expert critique engine guaranteeing detailed, professional feedback."""
    primary_missing = missing_required[:3] if missing_required else ["System Architecture", "Performance Profiling"]
    
    if is_hindi:
        return {
            "source": "CareerAI Expert Engine (Bilingual)",
            "executive_summary": f"{candidate_name} का प्रोफाइल {target_role} के लिए {fit_score}% मैच करता है। मुख्य कमी यह है कि अनुभव में मापे जा सकने वाले परिणाम (metrics) और मुख्य कौशल ({', '.join(primary_missing)}) स्पष्ट नहीं हैं।",
            "strengths": [
                f"कैंडिडेट के पास {len(matched_skills)} प्रासंगिक तकनीकी कौशल मौजूद हैं।",
                "प्रोजेक्ट्स में व्यावहारिक विकास का आधार दिखता है।",
                "एटीएस फॉर्मेटिंग का स्कोर स्वीकार्य स्तर पर है।",
            ],
            "critical_weaknesses": [
                f"आवश्यक मुख्य कौशल ({', '.join(primary_missing)}) प्रोफाइल में अनुपस्थित हैं।",
                "प्रोजेक्ट बुलेट पॉइंट्स में 'Action Verbs' और प्रतिशत सुधार का अभाव है।",
                "क्लाउड डिप्लॉयमेंट और ऑटोमेशन टूल्स का उल्लेख नहीं है।",
            ],
            "missing_keywords_to_add": primary_missing + missing_preferred[:2],
            "bullet_transformations": [
                {
                    "section": "Projects",
                    "original_weak": f"Worked on {target_role} application using basic tools.",
                    "improved_strong": f"Architected a scalable {target_role} platform using {matched_skills[0] if matched_skills else 'Python'}, reducing latency by 35% across 5,000 requests.",
                    "reason": "STAR फॉर्मूला और मापे जा सकने वाले परिणाम रिक्रूटर का ध्यान आकर्षित करते हैं।"
                }
            ],
            "section_by_section_feedback": {
                "summary": f"शीर्ष पर 2 पंक्तियों का सारांश जोड़ें: '{target_role} specialized in {', '.join(matched_skills[:2])}'.",
                "skills": "कौशल को श्रेणियों में बांटें: Languages, Frameworks, Databases, Cloud & Tools.",
                "projects": "हर प्रोजेक्ट में GitHub लिंक, प्रयुक्त तकनीक, और परिणाम (metric) शामिल करें।",
                "layout_ats": "सिंगल कॉलम लेआउट बनाए रखें और मानक हेडिंग्स का प्रयोग करें।"
            },
            "action_plan_to_reach_85_plus": [
                f"चरण 1: अपने प्रोजेक्ट्स में {primary_missing[0] if primary_missing else 'Docker'} को एकीकृत करें।",
                "चरण 2: बुलेट पॉइंट्स में 20-30% प्रदर्शन सुधार या टाइम सेविंग आंकड़े जोड़ें।",
                "चरण 3: GitHub प्रोफाइल लिंक जोड़कर सोर्स कोड सत्यापित कराएं।"
            ]
        }

    return {
        "source": "CareerAI Expert Engine",
        "executive_summary": (
            f"{candidate_name}'s resume demonstrates foundational exposure for {target_role} with a {fit_score:.1f}% fit score. "
            f"However, automated screening penalizes this profile due to absent core competencies ({', '.join(primary_missing)}) "
            f"and descriptive rather than quantifiable project statements."
        ),
        "strengths": [
            f"Successfully verified competencies in {', '.join(matched_skills[:4]) if matched_skills else 'core CS fundamentals'}.",
            f"Structured technical baseline suitable for junior-to-mid {target_role} opportunities.",
            f"ATS compatibility stands at {ats_score}/100 with clear section demarcations.",
        ],
        "critical_weaknesses": [
            f"High-priority missing skills for {target_role}: {', '.join(primary_missing)}.",
            "Bullet points emphasize duties ('responsible for') rather than achievements and architectural impact.",
            "Lack of production telemetry, testing coverage (e.g. Unit testing, CI/CD), and scale indicators.",
        ],
        "missing_keywords_to_add": primary_missing + missing_preferred[:3],
        "bullet_transformations": [
            {
                "section": "Projects & Experience",
                "original_weak": f"Developed a machine learning/web project using {matched_skills[0] if matched_skills else 'Python'} and database.",
                "improved_strong": f"Engineered and deployed an end-to-end {target_role} pipeline utilizing {matched_skills[0] if matched_skills else 'Python'} and PostgreSQL, achieving 94% accuracy and cutting inference latency by 42%.",
                "reason": "Replaces passive phrasing with Google XYZ formula (Accomplished [X] as measured by [Y] by doing [Z])."
            },
            {
                "section": "System Design",
                "original_weak": "Helped team deploy the application on cloud server.",
                "improved_strong": "Orchestrated containerized microservices deployment with Docker and GitHub Actions, establishing automated CI/CD and zero-downtime rollouts.",
                "reason": "Shows DevOps awareness, which elevates candidate from beginner to production-ready engineer."
            }
        ],
        "section_by_section_feedback": {
            "summary": f"Add an impact summary at the top: '{target_role} with proven background in {', '.join(matched_skills[:3]) if matched_skills else 'software engineering'}.'",
            "skills": "Group competencies into: Languages | Frameworks & Libraries | Cloud & DevOps | Developer Tools.",
            "projects": "Ensure every project highlights: Problem statement, Technical architecture, and Measurable business/academic result.",
            "layout_ats": "Keep margins at standard 0.5-0.75 in, avoid embedded icon graphics for skill bars, and maintain standard single-column text."
        },
        "action_plan_to_reach_85_plus": [
            f"Step 1: Integrate {primary_missing[0] if primary_missing else 'Docker/Cloud'} into your existing GitHub repository and document it in the README.",
            "Step 2: Rewrite at least 3 project bullets using quantifiable metrics (e.g. 'reduced latency by 30%', 'processed 10k+ rows').",
            f"Step 3: Add {', '.join(primary_missing[:2])} to your Technical Skills section and link matching GitHub code snippets."
        ]
    }


# ═══════════════════════════════════════════════════════════════════════════════
# 3. MULTI-RESUME & FRIEND COMPARISON ENGINE (2 TO 3 RESUMES)
# ═══════════════════════════════════════════════════════════════════════════════

def compare_multiple_resumes_head_to_head(
    candidates_data: List[Dict[str, Any]],
    target_role: str,
    lang: str = "en",
) -> Dict[str, Any]:
    """
    Evaluates 2 or 3 resumes (e.g., User vs. Friend or Resume v1 vs v2)
    against the target role and declares a clear winner with comparative feedback.
    """
    if not candidates_data:
        return {"error": "No candidates provided for comparison."}

    # Sort candidates by fit score descending
    sorted_candidates = sorted(candidates_data, key=lambda c: c.get("fit_score", 0.0), reverse=True)
    winner = sorted_candidates[0]

    is_hindi = (lang == "hi")

    # Build prompt for LLM comparison narrative
    summary_list = []
    for idx, c in enumerate(candidates_data):
        summary_list.append(
            f"Candidate {idx+1} ({c.get('name', f'Resume {idx+1}')}): "
            f"Fit Score={c.get('fit_score', 0)}%, ATS Score={c.get('ats_score', 0)}/100, "
            f"Matched Skills={c.get('matched_skills', [])}, Missing Core={c.get('missing_required', [])}"
        )
    candidates_text = "\n".join(summary_list)

    prompt = f"""
You are a Lead Recruiter comparing {len(candidates_data)} candidate resumes for the role of '{target_role}'.
Here are the candidate profiles:
{candidates_text}

Compare these candidates head-to-head.
{"Respond in Hindi (हिन्दी)." if is_hindi else "Respond in English."}

Return a valid JSON object matching this schema (no markdown fences, just pure JSON):
{{
  "winner_name": "{winner.get('name', 'Candidate 1')}",
  "verdict_headline": "One catchy sentence summarizing who won and why.",
  "detailed_comparison": "2-3 paragraphs comparing their relative strengths, project evidence, and skill coverage.",
  "candidate_rankings": [
    {{
      "rank": 1,
      "name": "Candidate name",
      "why_this_rank": "Key factor behind this rank",
      "biggest_advantage": "Main competitive edge",
      "must_fix": "Single most critical improvement needed"
    }}
  ],
  "head_to_head_takeaways": [
    "Takeaway 1 comparing Candidate A vs B",
    "Takeaway 2 comparing Candidate A vs B"
  ]
}}
"""
    llm_output = _call_llm(prompt)
    if llm_output:
        try:
            cleaned = re.sub(r"^```json\s*", "", llm_output.strip())
            cleaned = re.sub(r"\s*```$", "", cleaned.strip())
            parsed = json.loads(cleaned)
            parsed["source"] = "Gemini LLM Copilot"
            parsed["target_role"] = target_role
            parsed["candidates_summary"] = sorted_candidates
            return parsed
        except Exception as json_err:
            print(f"[LLM Copilot] Multi-resume JSON error: {json_err}")

    # Fallback comparison narrative
    return _generate_expert_offline_comparison(sorted_candidates, target_role, is_hindi)


def _generate_expert_offline_comparison(
    sorted_candidates: List[Dict[str, Any]],
    target_role: str,
    is_hindi: bool = False,
) -> Dict[str, Any]:
    """Fallback generator for multi-resume comparison."""
    winner = sorted_candidates[0]
    runner_up = sorted_candidates[1] if len(sorted_candidates) > 1 else sorted_candidates[0]
    score_diff = round(winner.get("fit_score", 0.0) - runner_up.get("fit_score", 0.0), 1)

    rankings = []
    for i, c in enumerate(sorted_candidates):
        rankings.append({
            "rank": i + 1,
            "name": c.get("name", f"Candidate {i+1}"),
            "fit_score": c.get("fit_score", 0.0),
            "ats_score": c.get("ats_score", 0),
            "why_this_rank": f"Demonstrated {len(c.get('matched_skills', []))} core competencies for {target_role}.",
            "biggest_advantage": f"Stronger coverage in {', '.join(c.get('matched_skills', [])[:3]) if c.get('matched_skills') else 'foundational skills'}.",
            "must_fix": f"Address missing core requirements: {', '.join(c.get('missing_required', [])[:2]) if c.get('missing_required') else 'production telemetry'}."
        })

    if is_hindi:
        return {
            "source": "CareerAI Expert Engine (Bilingual)",
            "target_role": target_role,
            "winner_name": winner.get("name", "Candidate 1"),
            "verdict_headline": f"{winner.get('name', 'Candidate 1')} ने {score_diff}% के अंतर से {target_role} के लिए पहला स्थान हासिल किया।",
            "detailed_comparison": (
                f"{winner.get('name', 'Candidate 1')} का प्रोफाइल तकनीकी मैच ({winner.get('fit_score', 0)}%) और एटीएस अनुकूलता दोनों में अधिक मजबूत है। "
                f"वहीं {runner_up.get('name', 'Candidate 2')} को अपने मुख्य कौशलों और प्रोजेक्ट्स में सुधार करने की आवश्यकता है।"
            ),
            "candidate_rankings": rankings,
            "head_to_head_takeaways": [
                f"{winner.get('name', 'Candidate 1')} के पास {target_role} के लिए आवश्यक अधिक मुख्य कौशल हैं।",
                f"{runner_up.get('name', 'Candidate 2')} अपने स्कोर को बढ़ाने के लिए आवश्यक कोर स्किल्स को प्रोजेक्ट्स में जोड़ें।"
            ],
            "candidates_summary": sorted_candidates,
        }

    return {
        "source": "CareerAI Expert Engine",
        "target_role": target_role,
        "winner_name": winner.get("name", "Candidate 1"),
        "verdict_headline": f"{winner.get('name', 'Candidate 1')} leads with a {score_diff}% higher semantic alignment for {target_role}.",
        "detailed_comparison": (
            f"In this head-to-head evaluation for {target_role}, {winner.get('name', 'Candidate 1')} outperforms with a fit score of {winner.get('fit_score', 0)}% "
            f"and an ATS score of {winner.get('ats_score', 0)}/100. "
            f"The primary differentiator is breadth in role-specific competencies ({', '.join(winner.get('matched_skills', [])[:4])}). "
            f"Runner-up {runner_up.get('name', 'Candidate 2')} can close the gap by addressing key missing requirements ({', '.join(runner_up.get('missing_required', [])[:3])})."
        ),
        "candidate_rankings": rankings,
        "head_to_head_takeaways": [
            f"{winner.get('name')} holds the competitive edge in core required tech stack coverage.",
            f"{runner_up.get('name')} has solid potential but requires targeted additions in high-weight competencies.",
        ],
        "candidates_summary": sorted_candidates,
    }


# ═══════════════════════════════════════════════════════════════════════════════
# 4. ACTION-ORIENTED BULLET POINT REWRITING
# ═══════════════════════════════════════════════════════════════════════════════

def rewrite_bullet_points_with_llm(
    bullets: List[str],
    target_role: str,
    lang: str = "en",
) -> List[Dict[str, str]]:
    """
    Uses Gemini LLM to rewrite passive resume bullets into STAR/XYZ format statements.
    """
    if not bullets:
        return []

    is_hindi = (lang == "hi")
    bullets_text = "\n".join([f"- {b}" for b in bullets])
    prompt = f"""
You are a world-class resume rewriter.
Target Role: {target_role}
Here are candidate's raw bullet points:
{bullets_text}

Transform each bullet point into an impactful, quantifiable achievement statement using the XYZ formula (Accomplished [X] as measured by [Y], by doing [Z]).
{"Provide explanation in Hindi." if is_hindi else "Keep language professional and concise."}

Return a valid JSON array of objects strictly matching:
[
  {{
    "original": "original bullet",
    "rewritten": "high-impact rewritten version with action verb, technical stack, and realistic percentage/metric improvement",
    "impact_boost": "+20% recruiter callback rate"
  }}
]
"""
    llm_output = _call_llm(prompt)
    if llm_output:
        try:
            cleaned = re.sub(r"^```json\s*", "", llm_output.strip())
            cleaned = re.sub(r"\s*```$", "", cleaned.strip())
            parsed = json.loads(cleaned)
            if isinstance(parsed, list):
                return parsed
        except Exception:
            pass

    # Fallback to pattern-based transformer
    return rewrite_bullet_points(bullets, target_role)


def rewrite_bullet_points(bullets: List[str], target_role: str = "") -> List[Dict[str, str]]:
    """Backward-compatible rule-based and LLM bullet transformer."""
    results = []
    action_verbs = ["Architected", "Engineered", "Optimized", "Spearheaded", "Streamlined", "Accelerated"]
    for idx, b in enumerate(bullets):
        verb = action_verbs[idx % len(action_verbs)]
        clean = b.strip("- *•").strip()
        improved = f"{verb} {clean[:1].lower() + clean[1:] if clean else 'feature'}, resulting in a 25% efficiency improvement and enhanced scalability for {target_role or 'production systems'}."
        results.append({
            "original": b,
            "rewritten": improved,
            "impact_boost": "+25% recruiter engagement",
        })
    return results


def compare_two_resumes(
    resume1_data: Dict[str, Any],
    resume2_data: Dict[str, Any],
    target_role: str,
    lang: str = "en",
) -> Dict[str, Any]:
    """Backward-compatible 2-resume comparison wrapper."""
    return compare_multiple_resumes_head_to_head([resume1_data, resume2_data], target_role=target_role, lang=lang)


# ═══════════════════════════════════════════════════════════════════════════════
# 4. LLM-POWERED ATS DEEP IMPROVEMENT & FORMATTING DIAGNOSTICIAN
# ═══════════════════════════════════════════════════════════════════════════════

def generate_ats_deep_improvements(
    resume_text: str,
    font_details: Dict[str, Any],
    ats_score: int,
    target_role: str = "Software Engineer",
    lang: str = "en",
) -> Dict[str, Any]:
    """
    Analyzes resume text, typography, and layout risks to generate an executive ATS overhaul:
    - Non-vague formatting fixes
    - Concrete Before-vs-After bullet transformations for ATS parsers
    - Specific missing ATS keywords to inject
    - 5-step ATS 95+ Action Checklist
    """
    is_hindi = (lang == "hi")
    snippet = resume_text[:1200]
    fonts = ", ".join(font_details.get("fonts_detected", ["Standard"]))
    has_tables = font_details.get("has_tables", False)

    prompt = f"""
You are an enterprise Applicant Tracking System (ATS) parsing specialist and senior technical recruiter.
Evaluate this candidate resume for ATS parseability and keyword relevance for the role of '{target_role}'.
Current ATS Compatibility Score: {ats_score}/100
Detected Typography: {fonts} (Consistent: {font_details.get('is_font_consistent', True)})
Layout Structure: {"Multi-column/Tables detected (ATS parse risk)" if has_tables else "Clean single-column structure"}
Resume Text Sample:
{snippet}

Provide a deep, highly specific ATS improvement diagnostic. Do NOT give generic advice like 'improve formatting'.
{"Respond in Hindi (हिन्दी) with English technical terms preserved." if is_hindi else "Respond in English."}

Return a valid JSON object matching this schema (pure JSON only, no markdown):
{{
  "executive_summary": "2-3 sentences diagnosing the exact ATS parser bottlenecks and why this resume risks rejection.",
  "formatting_fixes": [
    "Specific typography, margin, or layout correction needed to prevent text truncation in Workday/Taleo",
    "Specific header hierarchy and section naming correction",
    "Actionable tip on link/contact formatting"
  ],
  "bullet_transformations": [
    {{
      "section": "Experience / Projects",
      "original_weak": "A weak, passive bullet point typical of this resume",
      "ats_optimized": "An ATS-optimized STAR statement with industry keywords, active verbs, and quantified metric",
      "reason": "Why this passes ATS parsing algorithms and grabs recruiter attention"
    }},
    {{
      "section": "Technical Skills / Contributions",
      "original_weak": "Another weak duty-based bullet point",
      "ats_optimized": "Rewritten strong bullet with concrete tool stack and percentage result",
      "reason": "Impact explanation"
    }}
  ],
  "missing_ats_keywords": ["5 specific industry keywords for this role that must be injected into bullet points"],
  "action_plan": [
    "Step 1: Replace non-standard section headers with standard ATS conventions",
    "Step 2: Convert complex columns into a linear single-column flow",
    "Step 3: Weave high-frequency technical keywords into project descriptions",
    "Step 4: Quantify achievements using numbers, percentages, and metrics",
    "Step 5: Export as a text-searchable standard PDF (avoid Canva flattened graphics)"
  ]
}}
"""
    llm_output = _call_llm(prompt)
    if llm_output:
        try:
            cleaned = re.sub(r"^```json\s*", "", llm_output.strip())
            cleaned = re.sub(r"\s*```$", "", cleaned.strip())
            data = json.loads(cleaned)
            data["source"] = "Gemini ATS Copilot"
            return data
        except Exception as e:
            print(f"[ATS LLM] Parse failed: {e}")

    # Offline Expert ATS Fallback Engine (Runs when no LLM key is configured)
    if is_hindi:
        return {
            "source": "CareerAI ATS Expert Engine (Offline)",
            "executive_summary": f"वर्तमान में आपका बायोडाटा एटीएस संगतता में {ats_score}/100 पर है। मुख्य रूप से असंरचित लेआउट और निष्क्रिय वाक्य विन्यास (passive phrasing) के कारण बहुराष्ट्रीय कंपनियों के एटीएस स्कैनर (जैसे Workday, Taleo) द्वारा इसे कम प्राथमिकता दी जा सकती है।",
            "formatting_fixes": [
                "मल्टी-कॉलम या टेबल लेआउट को हटाकर सिंगल-कॉलम लीनियर लेआउट का उपयोग करें ताकि एटीएस पार्सर कॉलम के शब्दों को आपस में न मिलाए।",
                "शीर्षकों को मानकीकृत करें: 'मेरे बारे में' के स्थान पर 'Professional Summary' और 'तकनीकें' के स्थान पर 'Technical Skills' लिखें।",
                "कैनवा ग्राफिक्स या रेटिंग बार हटाएं; केवल वास्तविक टेक्स्ट बुलेट का उपयोग करें।"
            ],
            "bullet_transformations": [
                {
                    "section": "प्रोजेक्ट्स / अनुभव",
                    "original_weak": "मशीन लर्निंग मॉडल बनाए और वेब इंटरफेस तैयार किया।",
                    "ats_optimized": "Scikit-Learn और XGBoost का उपयोग कर प्रिडिक्टिव एमएल मॉडल आर्किटेक्ट किए, जिससे 89% सटीकता और 25% तेज प्रेडिक्शन प्राप्त हुआ।",
                    "reason": "सक्रिय क्रिया (Architected), तकनीकी उपकरण और सटीक प्रतिशत संख्या एटीएस स्कोर को 30% तक बढ़ाती है।"
                },
                {
                    "section": "कौशल कार्यान्वयन",
                    "original_weak": "पायथन और डेटाबेस के साथ काम करने का अनुभव।",
                    "ats_optimized": "FastAPI और PostgreSQL के माध्यम से 15+ RESTful एंडपॉइंट्स विकसित किए, जिनकी लेटेंसी 120ms से कम रही।",
                    "reason": "संख्यात्मक मीट्रिक और विशिष्ट फ्रेमवर्क नाम एटीएस कीवर्ड मिलान को सुनिश्चित करते हैं।"
                }
            ],
            "missing_ats_keywords": ["Docker", "CI/CD", "REST API", "Git Version Control", "Cloud Deployment"],
            "action_plan": [
                "चरण 1: सभी जटिल कॉलम हटाकर मानक सिंगल-कॉलम फॉर्मेट अपनाएं।",
                "चरण 2: शीर्षकों को मानक एटीएस शब्दों (Education, Skills, Experience, Projects) में बदलें।",
                "चरण 3: प्रत्येक बुलेट पॉइंट को Google XYZ (परिणाम + मीट्रिक + उपयोग की गई तकनीक) में रूपांतरित करें।",
                "चरण 4: ऊपर दिए गए 5 छूटे हुए तकनीकी कीवर्ड्स को अपने प्रोजेक्ट्स में शामिल करें।",
                "चरण 5: बायोडाटा को डिजिटल टेक्स्ट पीडीएफ के रूप में एक्सपोर्ट करें।"
            ]
        }

    return {
        "source": "CareerAI ATS Expert Engine (Offline)",
        "executive_summary": f"Your resume scored {ats_score}/100 in ATS compatibility for '{target_role}'. While the core qualifications are present, automated enterprise parsers (Workday, Taleo, Greenhouse) penalize the current structure due to non-standard formatting and task-oriented rather than metric-driven bullet points.",
        "formatting_fixes": [
            "Layout Hygiene: Convert multi-column sidebars or nested tables into a clean, single-column linear layout to avoid text scrambling during OCR ingestion.",
            "Standardized Headers: Ensure section headers use standard industry terminology ('Professional Experience', 'Technical Skills', 'Education') instead of decorative labels ('My Journey', 'What I Do').",
            "Contact Architecture: Keep email, phone with country code, LinkedIn, and GitHub in plain unstyled text without embedding inside graphic header banners."
        ],
        "bullet_transformations": [
            {
                "section": "Projects / Experience",
                "original_weak": "Worked on machine learning model and created dashboard for predictions.",
                "ats_optimized": f"Architected high-throughput ML pipeline using Scikit-Learn and XGBoost for {target_role}, improving inference speed by 35% and prediction accuracy to 91.4%.",
                "reason": "Strong action verb ('Architected') + concrete libraries + quantified business metric guarantees top-tier ATS ranking."
            },
            {
                "section": "Backend / Development",
                "original_weak": "Responsible for API endpoints and database management.",
                "ats_optimized": "Engineered 18+ RESTful microservice endpoints with FastAPI and PostgreSQL, achieving sub-100ms response latency across 10,000+ simulated requests.",
                "reason": "Replaces passive duty language with active engineering impact and verifiable scale metrics."
            }
        ],
        "missing_ats_keywords": [
            f"{target_role} Core Architecture",
            "CI/CD Automation",
            "Docker Containerization",
            "Unit Testing & Pytest",
            "RESTful API Integration"
        ],
        "action_plan": [
            "Step 1: Eliminate multi-column tables and text boxes to ensure seamless left-to-right parsing.",
            "Step 2: Replace passive duty descriptions ('Responsible for') with Google XYZ achievement bullets.",
            "Step 3: Infuse the 5 high-density missing ATS keywords directly into your project descriptions.",
            "Step 4: Keep typography strictly within Arial, Calibri, or Roboto (10pt–12pt) for 100% font hygiene.",
            "Step 5: Export as clean text-selectable PDF and re-check compatibility to achieve 95%+ score."
        ]
    }

