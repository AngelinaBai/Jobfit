from __future__ import annotations

import re
import unicodedata
from urllib.parse import unquote, urlsplit

from jobfit.models import Job


def _normalize_text(value: str | None) -> str:
    if not value:
        return ""
    normalized = unicodedata.normalize("NFKC", value).casefold()
    return " ".join(re.findall(r"[\w]+", normalized))


def _canonical_job_url(value: str | None) -> str:
    if not value:
        return ""
    try:
        parsed = urlsplit(value.strip())
    except ValueError:
        return ""
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        return ""
    host = parsed.hostname.casefold()
    if host.startswith("www."):
        host = host[4:]
    path = re.sub(r"/+", "/", unquote(parsed.path)).rstrip("/").casefold()
    if not path:
        return ""
    return f"{host}{path}"


def job_identity_keys(
    *, company: str | None, title: str | None, location: str | None, job_url: str | None
) -> set[str]:
    """Return conservative identities for a normalized job posting."""
    keys: set[str] = set()
    canonical_url = _canonical_job_url(job_url)
    if canonical_url:
        keys.add(f"url:{canonical_url}")

    normalized_company = _normalize_text(company)
    normalized_title = _normalize_text(title)
    normalized_location = _normalize_text(location)
    if normalized_company and normalized_title:
        keys.add(f"role:{normalized_company}|{normalized_title}|{normalized_location}")
    return keys


def job_duplicate_keys(job: Job) -> set[str]:
    """Return conservative identities used to suppress rediscovered jobs.

    These keys support non-destructive persistence and presentation checks; no
    job or application history is deleted when a duplicate is recognized.
    """
    return job_identity_keys(
        company=job.company,
        title=job.title,
        location=job.location,
        job_url=job.job_url,
    )


def deduplicate_jobs(jobs: list[Job]) -> list[Job]:
    """Keep the first occurrence of each posting identity without deleting data.

    Callers control which duplicate wins through input ordering. A match on
    either canonical URL or normalized company/title/location is sufficient.
    """
    unique: list[Job] = []
    seen_keys: set[str] = set()
    for job in jobs:
        keys = job_duplicate_keys(job)
        if keys and keys & seen_keys:
            continue
        unique.append(job)
        seen_keys.update(keys)
    return unique
