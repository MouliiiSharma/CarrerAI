"""
naukri_scraper.py
-------------------
Scrapes Naukri.com job listings for a given role keyword.
Saves RAW postings (one row per job posting) to data/raw_naukri_postings.csv

Why Selenium: Naukri renders job cards via JavaScript, so plain requests +
BeautifulSoup gets an empty/incomplete page. Selenium runs a real (headless)
Chrome browser so the page fully loads before we parse it.

SETUP (run once):
    pip install selenium webdriver-manager pandas beautifulsoup4

USAGE:
    python src/naukri_scraper.py

Notes:
- Naukri's HTML class names change periodically as they redesign the site.
  If this stops finding job cards, open the search results page in Chrome,
  right-click a job card -> Inspect, and update the CSS selectors below
  (marked with # SELECTOR).
- Keep pauses between requests (already built in) — don't remove the
  time.sleep() calls, and don't crank PAGES_PER_ROLE too high in one run.
- This is for a college project on public search-result data — respect
  Naukri's robots.txt / terms if you scale this up beyond a handful of pages.
"""

import time
import os
import pandas as pd
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service
from bs4 import BeautifulSoup

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(SCRIPT_DIR, "..", "data")

# Role keyword -> the same job_role name you want in industry_roles.csv
ROLE_KEYWORDS = {
    # Data Science & AI
    "data scientist": "Data Scientist",
    "machine learning engineer": "Machine Learning Engineer",
    "data analyst": "Data Analyst",
    "data engineer": "Data Engineer",
    "nlp engineer": "NLP Engineer",
    "computer vision engineer": "Computer Vision Engineer",
    "ai engineer": "AI Engineer",
    "deep learning engineer": "Deep Learning Engineer",

    # Web & Software Development
    "frontend developer": "Frontend Developer",
    "backend developer": "Backend Developer",
    "full stack developer": "Full Stack Developer",
    "software engineer": "Software Engineer",
    "mobile app developer": "Mobile App Developer",

    # Infra & Cloud
    "devops engineer": "DevOps Engineer",
    "cloud engineer": "Cloud Engineer",
    "site reliability engineer": "Site Reliability Engineer",
    "cybersecurity analyst": "Cybersecurity Analyst",

    # Testing & QA
    "qa engineer": "QA Engineer",
    "automation test engineer": "Automation Test Engineer",

    # Product & Design
    "product manager": "Product Manager",
    "ui ux designer": "UI/UX Designer",
    "business analyst": "Business Analyst",
}

PAGES_PER_ROLE = 2       # keep small at first (each page ~20 jobs)
SLEEP_BETWEEN_PAGES = 4  # seconds, be polite to the server


def build_driver():
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
    )
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=options)


def scrape_role(driver, keyword: str, job_role_label: str, pages: int = PAGES_PER_ROLE):
    """Scrape job postings for one role keyword, return list of dict rows."""
    rows = []
    slug = keyword.replace(" ", "-")
    for page in range(1, pages + 1):
        url = f"https://www.naukri.com/{slug}-jobs-{page}" if page > 1 else f"https://www.naukri.com/{slug}-jobs"
        print(f"  Fetching: {url}")
        driver.get(url)
        time.sleep(SLEEP_BETWEEN_PAGES)  # let JS render

        soup = BeautifulSoup(driver.page_source, "html.parser")

        # SELECTOR: job card container — Naukri has used "cust-job-tuple" and
        # "jobTuple" class names across redesigns. Try both.
        cards = soup.select("div.cust-job-tuple") or soup.select("article.jobTuple")

        if not cards:
            print(f"    No job cards found on page {page} — selectors may need updating.")
            continue

        for card in cards:
            # SELECTOR: job title
            title_el = card.select_one("a.title") or card.select_one("a.title.fw500")
            title = title_el.get_text(strip=True) if title_el else None

            # SELECTOR: company name
            company_el = card.select_one("a.comp-name") or card.select_one(".subTitle")
            company = company_el.get_text(strip=True) if company_el else None

            # SELECTOR: experience
            exp_el = card.select_one(".exp-wrap .expwdth") or card.select_one(".exp")
            experience = exp_el.get_text(strip=True) if exp_el else None

            # SELECTOR: skill tags — usually a <ul> of <li> tags at the bottom of the card
            skill_tags = card.select("ul.tags-gt li") or card.select(".tags li")
            skills = [s.get_text(strip=True) for s in skill_tags if s.get_text(strip=True)]

            if title and skills:
                rows.append({
                    "job_role": job_role_label,
                    "search_keyword": keyword,
                    "posting_title": title,
                    "company": company,
                    "experience": experience,
                    "skills": ", ".join(skills),
                })

        print(f"    Collected {len(cards)} cards so far -> {len(rows)} usable rows total for this role")

    return rows


def main():
    os.makedirs(DATA_DIR, exist_ok=True)
    driver = build_driver()
    all_rows = []
    try:
        for keyword, label in ROLE_KEYWORDS.items():
            print(f"Scraping role: {label} ({keyword})")
            rows = scrape_role(driver, keyword, label)
            all_rows.extend(rows)
    finally:
        driver.quit()

    df = pd.DataFrame(all_rows)
    out_path = os.path.join(DATA_DIR, "raw_naukri_postings.csv")
    df.to_csv(out_path, index=False)
    print(f"\nSaved {len(df)} raw postings -> {out_path}")


if __name__ == "__main__":
    main()