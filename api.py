from typing import Optional
from bs4 import BeautifulSoup
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import requests
import spacy
from spacy.matcher import PhraseMatcher

app = FastAPI()

origins = [
    "http://localhost:3000",   # <-- frontend dev port
    "http://localhost:5173",   # <-- vite frontend port
    "https://yourfrontenddomain.com"  # <-- your deployed frontend
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

nlp = spacy.load("en_core_web_sm")

skills = [
    "Python", "JavaScript", "React.js", "AWS", "Machine Learning", "Data Science"
    # add more if needed
]

matcher = PhraseMatcher(nlp.vocab)
patterns = [nlp(skill.lower()) for skill in skills]
matcher.add("SKILLS", patterns)

def extract_skills(text):
    doc = nlp(text.lower())
    matches = matcher(doc)
    extracted_skills = [doc[start:end].text for match_id, start, end in matches]
    return list(set(extracted_skills))


def fetchJobDecription(job_description_url):
    try:
        desc_response = requests.get(job_description_url, timeout=10)
        desc_response.raise_for_status()
    except Exception:
        raise HTTPException(status_code=500, detail="Failed to fetch job description")

    soup = BeautifulSoup(desc_response.content, "html.parser")
    job_criteria = soup.find("ul", class_="description__job-criteria-list")
    desc_section = soup.select_one("div.description__text.description__text--rich > section > div")
    job_apply_description = desc_section.get_text(separator=' ', strip=True) if desc_section else ""

    skills_required = extract_skills(job_apply_description)
    
    d = {
        "link": job_description_url,
        "skills required": skills_required,
        "seniority level": job_criteria.select_one("li:nth-child(1) > span").get_text(strip=True) if job_criteria else "NA",
        "employment type": job_criteria.select_one("li:nth-child(2) > span").get_text(strip=True) if job_criteria else "NA",
        "job function": job_criteria.select_one("li:nth-child(3) > span").get_text(strip=True) if job_criteria else "NA",
        "industries": job_criteria.select_one("li:nth-child(4) > span").get_text(strip=True) if job_criteria else "NA"
    }
    return d


def fetchJobs(role: str, location: Optional[str], start: int):
    try:
        role_encoded = role.replace(" ", "%20")

        # Default: global search
        if not location:
            location_list = ["Worldwide"]
        else:
            # Split multiple locations by comma
            location_list = [loc.strip() for loc in location.split(",") if loc.strip()]

        all_jobs = []

        for loc in location_list:
            location_encoded = loc.replace(" ", "%20")

            # Special handling for "Remote"
            if loc.lower() == "remote":
                url = f"https://in.linkedin.com/jobs/search?keywords={role_encoded}&f_WT=2&start={start}"
            else:
                url = f"https://in.linkedin.com/jobs/search?keywords={role_encoded}&location={location_encoded}&start={start}"

            response = requests.get(url, timeout=10)
            if response.status_code != 200:
                continue

            soup = BeautifulSoup(response.content, "html.parser")
            job_list = soup.select("ul > li > div.base-search-card")

            for i in job_list:
                job_data = {
                    "title": i.find('h3', class_='base-search-card__title').get_text(strip=True),
                    "company": i.select_one('div.base-search-card__info > h4 > a').get_text(strip=True) if i.select_one('div.base-search-card__info > h4 > a') else "Unknown",
                    "link": i.select_one('a').get('href'),
                    "location": loc if loc else "Not specified",
                    "list_date": i.select_one('div > time').get_text(strip=True) if i.select_one('div > time') else "Unknown"
                }
                all_jobs.append(job_data)

        return all_jobs

    except Exception:
        raise HTTPException(status_code=500, detail="Failed to fetch jobs")


@app.get("/api/jobs")
async def getJobs(
    role: str,
    location: Optional[str] = Query(None, description="Comma-separated locations like 'India,USA,Remote'"),
    page: int = 1
):
    start = (page - 1) * 25
    jobs = fetchJobs(role, location, start)
    return JSONResponse(content=jobs, media_type="application/json")


@app.get("/api/jobs/description")
async def getJobDescription(url: str):
    data = fetchJobDecription(url)
    return JSONResponse(content=data, media_type="application/json")
