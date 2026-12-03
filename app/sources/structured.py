"""Extract schema.org JobPosting data without interacting with application forms."""

import json
from bs4 import BeautifulSoup
from app.sources.common import clean_html, normalize_job


def job_postings(value):
    if isinstance(value, list):
        return [job for child in value for job in job_postings(child)]
    if not isinstance(value, dict):
        return []
    kind = value.get("@type", "")
    found = [value] if kind == "JobPosting" or isinstance(kind, list) and "JobPosting" in kind else []
    return found + [
        job for key in ("@graph", "mainEntity", "itemListElement", "item") for job in job_postings(value.get(key))
    ]


def structured_jobs(html):
    jobs = []
    for script in BeautifulSoup(html, "html.parser").select('script[type="application/ld+json"]'):
        try:
            jobs.extend(job_postings(json.loads(script.string or script.get_text())))
        except (ValueError, TypeError):
            continue
    return jobs


def address(value):
    if isinstance(value, list):
        return "; ".join(address(item) for item in value)
    if isinstance(value, dict):
        if "address" in value:
            return address(value["address"])
        parts = [
            address(value[key]) for key in ("addressLocality", "addressRegion", "addressCountry") if value.get(key)
        ]
        return ", ".join(parts) or str(value.get("name") or "")
    return str(value or "")


def parse_posting(item, company, page_url):
    employer = item.get("hiringOrganization") or {}
    company = str(employer.get("name") or company) if isinstance(employer, dict) else company
    identifier = item.get("identifier") or ""
    identifier = identifier.get("value") or identifier.get("name") if isinstance(identifier, dict) else identifier
    url = item.get("url") or item.get("sameAs") or page_url
    return normalize_job(
        source=f"career_page:{company.casefold().replace(' ', '_')}",
        source_id=identifier or url,
        title=item.get("title"),
        company=company,
        location=address(item.get("jobLocation")),
        url=url,
        description=clean_html(item.get("description")),
        posted_at=item.get("datePosted"),
        remote="telecommute" in str(item.get("jobLocationType")).casefold(),
        employment_type=item.get("employmentType", ""),
        eligibility=address(item.get("applicantLocationRequirements")),
        description_quality="full",
    )
