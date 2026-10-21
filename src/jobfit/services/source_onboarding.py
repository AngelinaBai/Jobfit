from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from jobfit.connectors.base import JobConnector, NormalizedJob
from jobfit.models import Job, JobSource
from jobfit.services.filtering import DEFAULT_OPPORTUNITY_TYPE, matches_opportunity_type
from jobfit.services.matching import CareerTrack, SponsorshipAssessment, score_job
from jobfit.services.career_discovery import CareerSourceDetection
from jobfit.services.scan_verification import verify_scan_jobs


class SourceVerificationInconclusive(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class VerifiedSourceCandidate:
    detection: CareerSourceDetection
    jobs: tuple[NormalizedJob, ...]


def required_opportunities(jobs: list[NormalizedJob]) -> list[NormalizedJob]:
    """Keep current-profile new-grad jobs without known eligibility conflicts."""
    qualified: list[NormalizedJob] = []
    for job in jobs:
        if not matches_opportunity_type(
            job.title, DEFAULT_OPPORTUNITY_TYPE, job.description
        ):
            continue
        result = score_job(cast(Job, job))
        if result.career_track not in {CareerTrack.TECH, CareerTrack.QUANT}:
            continue
        if result.title_seniority in {"mid", "senior"}:
            continue
        if result.degree.value == "phd-required":
            continue
        if result.location_region not in {"us", "china", "singapore", "unknown"}:
            continue
        if (
            result.location_region == "us"
            and result.sponsorship == SponsorshipAssessment.LIKELY_NOT_COMPATIBLE
        ):
            continue
        qualified.append(job)
    return qualified


def verify_source_candidate(
    *,
    company_name: str,
    detection: CareerSourceDetection,
    connector: JobConnector,
) -> VerifiedSourceCandidate:
    """Extract and validate jobs before a monitored source is persisted."""
    candidate = JobSource(
        company_name=company_name.strip(),
        source_type=detection.source_type,
        source_identifier=detection.source_identifier,
        careers_url=detection.careers_url,
        enabled=True,
    )
    extracted = connector.fetch_jobs(
        source_identifier=detection.source_identifier,
        company_name=company_name.strip(),
    )
    verified = verify_scan_jobs(candidate, extracted)
    if not verified:
        raise SourceVerificationInconclusive(
            "No individual job listings could be verified. The board may truly be empty, "
            "or its page format may not be supported yet; the source was not added."
        )
    return VerifiedSourceCandidate(detection=detection, jobs=tuple(verified))
