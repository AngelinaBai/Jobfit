from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from jobfit.models import Application, Job, JobSource, ScanRun, SourceType


@dataclass(frozen=True, slots=True)
class SeedSource:
    company_name: str
    source_type: str
    source_identifier: str
    careers_url: str


DEFAULT_SOURCES = (
    SeedSource("Anthropic", SourceType.GREENHOUSE.value, "anthropic", "https://job-boards.greenhouse.io/anthropic"),
    SeedSource("Stripe", SourceType.GREENHOUSE.value, "stripe", "https://job-boards.greenhouse.io/stripe"),
    SeedSource("Databricks", SourceType.GREENHOUSE.value, "databricks", "https://job-boards.greenhouse.io/databricks"),
    SeedSource("Scale AI", SourceType.GREENHOUSE.value, "scaleai", "https://job-boards.greenhouse.io/scaleai"),
    SeedSource("Perplexity", SourceType.ASHBY.value, "perplexity", "https://jobs.ashbyhq.com/perplexity"),
    SeedSource("MotherDuck", SourceType.ASHBY.value, "motherduck", "https://jobs.ashbyhq.com/motherduck"),
    SeedSource("OpenEvidence", SourceType.ASHBY.value, "openevidence", "https://jobs.ashbyhq.com/openevidence"),
    SeedSource("Snorkel AI", SourceType.GREENHOUSE.value, "snorkelai", "https://job-boards.greenhouse.io/snorkelai"),
    SeedSource("Hightouch", SourceType.GREENHOUSE.value, "hightouch", "https://job-boards.greenhouse.io/hightouch"),
    SeedSource("Replit", SourceType.ASHBY.value, "replit", "https://jobs.ashbyhq.com/replit"),
    SeedSource("Cognition", SourceType.ASHBY.value, "cognition", "https://jobs.ashbyhq.com/cognition"),
    SeedSource("Exa", SourceType.ASHBY.value, "exa", "https://jobs.ashbyhq.com/exa"),
    SeedSource("OpenRouter", SourceType.ASHBY.value, "openrouter", "https://jobs.ashbyhq.com/openrouter"),
    SeedSource("PDT Partners", SourceType.GREENHOUSE.value, "pdtpartners", "https://job-boards.greenhouse.io/pdtpartners"),
    SeedSource("Netic", SourceType.ASHBY.value, "netic", "https://jobs.ashbyhq.com/netic"),
    SeedSource("Foxglove", SourceType.ASHBY.value, "foxglove", "https://jobs.ashbyhq.com/foxglove"),
    SeedSource("Nightfall AI", SourceType.ASHBY.value, "nightfall-ai", "https://jobs.ashbyhq.com/nightfall-ai"),
    SeedSource("DRW", SourceType.GREENHOUSE.value, "drweng", "https://job-boards.greenhouse.io/drweng"),
    SeedSource("Seven Research", SourceType.GREENHOUSE.value, "sevenresearch", "https://job-boards.greenhouse.io/sevenresearch"),
    SeedSource("WorldQuant", SourceType.GREENHOUSE.value, "worldquant", "https://job-boards.greenhouse.io/worldquant"),
    SeedSource("IMC", SourceType.GREENHOUSE.value, "imc", "https://job-boards.greenhouse.io/imc"),
    SeedSource("Firetiger", SourceType.ASHBY.value, "firetiger", "https://jobs.ashbyhq.com/firetiger"),
    SeedSource("Spectral Labs", SourceType.ASHBY.value, "spectral labs", "https://jobs.ashbyhq.com/Spectral%20Labs"),
    SeedSource("Notion", SourceType.ASHBY.value, "notion", "https://jobs.ashbyhq.com/notion"),
    SeedSource("Figma", SourceType.GREENHOUSE.value, "figma", "https://job-boards.greenhouse.io/figma"),
    SeedSource("Robinhood", SourceType.GREENHOUSE.value, "robinhood", "https://job-boards.greenhouse.io/robinhood"),
    SeedSource("Datadog", SourceType.GREENHOUSE.value, "datadog", "https://job-boards.greenhouse.io/datadog"),
    SeedSource("DV Trading", SourceType.GREENHOUSE.value, "dvtrading", "https://job-boards.greenhouse.io/dvtrading"),
    SeedSource("Akuna Capital", SourceType.GREENHOUSE.value, "akunacapital", "https://job-boards.greenhouse.io/akunacapital"),
    SeedSource("Virtu", SourceType.GREENHOUSE.value, "virtu", "https://job-boards.greenhouse.io/virtu"),
    SeedSource("Five Rings", SourceType.GREENHOUSE.value, "fiveringsllc", "https://job-boards.greenhouse.io/fiveringsllc"),
    SeedSource("Point72", SourceType.GREENHOUSE.value, "point72", "https://job-boards.greenhouse.io/point72"),
    SeedSource("Optiver", SourceType.GREENHOUSE.value, "optiverus", "https://job-boards.greenhouse.io/optiverus"),
    SeedSource("Old Mission", SourceType.GREENHOUSE.value, "oldmissioncapital", "https://job-boards.greenhouse.io/oldmissioncapital"),
    SeedSource("Roblox", SourceType.GREENHOUSE.value, "roblox", "https://job-boards.greenhouse.io/roblox"),
    SeedSource("Samsara", SourceType.GREENHOUSE.value, "samsara", "https://job-boards.greenhouse.io/samsara"),
    SeedSource("Verkada", SourceType.GREENHOUSE.value, "verkada", "https://job-boards.greenhouse.io/verkada"),
    SeedSource("Maximor AI", SourceType.ASHBY.value, "maximor", "https://jobs.ashbyhq.com/maximor"),
    SeedSource("Retell AI", SourceType.ASHBY.value, "retell-ai", "https://jobs.ashbyhq.com/retell-ai"),
    SeedSource("Primer", SourceType.ASHBY.value, "primer", "https://jobs.ashbyhq.com/primer"),
    SeedSource("Junior AI", SourceType.ASHBY.value, "junior", "https://jobs.ashbyhq.com/junior"),
    SeedSource("Anthelion Capital", SourceType.ASHBY.value, "anthelioncap", "https://jobs.ashbyhq.com/anthelioncap"),
    SeedSource("Together AI", SourceType.GREENHOUSE.value, "togetherai", "https://job-boards.greenhouse.io/togetherai"),
    SeedSource("SingleStore", SourceType.GREENHOUSE.value, "singlestore", "https://job-boards.greenhouse.io/singlestore"),
    SeedSource("Perpay", SourceType.GREENHOUSE.value, "perpay", "https://job-boards.greenhouse.io/perpay"),
    SeedSource("Quadrillion Labs", SourceType.ASHBY.value, "quadrillion-labs", "https://jobs.ashbyhq.com/quadrillion-labs"),
    SeedSource("Prophet Security", SourceType.ASHBY.value, "prophet-security", "https://jobs.ashbyhq.com/prophet-security"),
    SeedSource("Genius AI", SourceType.ASHBY.value, "geniusai", "https://jobs.ashbyhq.com/geniusai"),
    SeedSource("Decagon", SourceType.ASHBY.value, "decagon", "https://jobs.ashbyhq.com/decagon"),
    SeedSource("Phoebe", SourceType.ASHBY.value, "phoebe-work", "https://jobs.ashbyhq.com/phoebe-work"),
    SeedSource("WeRide", SourceType.LEVER.value, "weride", "https://jobs.lever.co/weride"),
    SeedSource("Cyvl", SourceType.ASHBY.value, "cyvl", "https://jobs.ashbyhq.com/cyvl"),
    SeedSource("Circleback", SourceType.ASHBY.value, "circleback", "https://jobs.ashbyhq.com/circleback"),
    SeedSource("Melius", SourceType.ASHBY.value, "melius", "https://jobs.ashbyhq.com/melius"),
    SeedSource("Pylon", SourceType.ASHBY.value, "pylon-labs", "https://jobs.ashbyhq.com/pylon-labs"),
    SeedSource("Pika", SourceType.ASHBY.value, "pika", "https://jobs.ashbyhq.com/pika"),
    SeedSource("Ellipsis Labs", SourceType.ASHBY.value, "ellipsislabs", "https://jobs.ashbyhq.com/ellipsislabs"),
    SeedSource("Forus", SourceType.ASHBY.value, "forus", "https://jobs.ashbyhq.com/forus"),
    SeedSource("Zip", SourceType.ASHBY.value, "zip", "https://jobs.ashbyhq.com/zip"),
    SeedSource("Cursor", SourceType.ASHBY.value, "cursor", "https://jobs.ashbyhq.com/cursor"),
    SeedSource("Ramp", SourceType.ASHBY.value, "ramp", "https://jobs.ashbyhq.com/ramp"),
    SeedSource("Applied Intuition", SourceType.ASHBY.value, "applied", "https://jobs.ashbyhq.com/applied"),
    SeedSource("Arch", SourceType.ASHBY.value, "arch.co", "https://jobs.ashbyhq.com/arch.co"),
    SeedSource("Klaviyo Campus", SourceType.GREENHOUSE.value, "klaviyocampus", "https://job-boards.greenhouse.io/klaviyocampus"),
    SeedSource("ID.me University Recruiting", SourceType.GREENHOUSE.value, "idmeuniversityrecruiting", "https://job-boards.greenhouse.io/idmeuniversityrecruiting"),
    SeedSource("Freeform", SourceType.GREENHOUSE.value, "freeformfuturecorp", "https://job-boards.greenhouse.io/freeformfuturecorp"),
    SeedSource("Sage", SourceType.GREENHOUSE.value, "sage49", "https://job-boards.greenhouse.io/sage49"),
    SeedSource("Viam", SourceType.GREENHOUSE.value, "viamrobotics", "https://job-boards.greenhouse.io/viamrobotics"),
    SeedSource("HP IQ", SourceType.GREENHOUSE.value, "hpiq", "https://job-boards.greenhouse.io/hpiq"),
    SeedSource("Vercel", SourceType.GREENHOUSE.value, "vercel", "https://job-boards.greenhouse.io/vercel"),
    SeedSource("Atoms", SourceType.GREENHOUSE.value, "cssmerge", "https://job-boards.greenhouse.io/cssmerge"),
)
DEFAULT_GREENHOUSE_SOURCES = DEFAULT_SOURCES


def add_source(
    session: Session,
    *,
    company_name: str,
    source_identifier: str,
    careers_url: str | None,
    source_type: str = SourceType.GREENHOUSE.value,
) -> tuple[JobSource, bool]:
    if source_type not in {item.value for item in SourceType if item != SourceType.BROWSER_IMPORT}:
        raise ValueError(f"Unsupported source type: {source_type}")
    normalized_identifier = _normalize_source_identifier(source_type, source_identifier)
    existing = session.scalar(
        select(JobSource).where(
            JobSource.source_type == source_type,
            JobSource.source_identifier == normalized_identifier,
        )
    )
    if existing is not None:
        existing.company_name = company_name.strip()
        existing.careers_url = careers_url
        existing.enabled = True
        session.commit()
        return existing, False

    source = JobSource(
        company_name=company_name.strip(),
        source_type=source_type,
        source_identifier=normalized_identifier,
        careers_url=careers_url,
        enabled=True,
    )
    session.add(source)
    session.commit()
    session.refresh(source)
    return source, True


def get_or_create_browser_source(session: Session, platform: str) -> JobSource:
    normalized = (platform or "browser").strip().lower()[:255]
    existing = session.scalar(
        select(JobSource).where(
            JobSource.source_type == SourceType.BROWSER_IMPORT.value,
            JobSource.source_identifier == normalized,
        )
    )
    if existing:
        return existing
    source = JobSource(
        company_name=f"{normalized.title()} imports",
        source_type=SourceType.BROWSER_IMPORT.value,
        source_identifier=normalized,
        careers_url=None,
        enabled=False,
    )
    session.add(source)
    session.commit()
    session.refresh(source)
    return source


def seed_default_sources(session: Session) -> tuple[int, int]:
    added = existing = 0
    for source in DEFAULT_SOURCES:
        _, created = add_source(
            session,
            company_name=source.company_name,
            source_type=source.source_type,
            source_identifier=source.source_identifier,
            careers_url=source.careers_url,
        )
        if created:
            added += 1
        else:
            existing += 1
    return added, existing


def seed_qualified_sources(
    session: Session,
    *,
    timeout_seconds: float,
) -> tuple[int, int, int]:
    """Add unseen defaults only after a live board exposes a required opportunity."""
    # Import locally to keep the basic source-management service lightweight
    # and make the network boundary explicit.
    from jobfit.connectors.factory import build_connector
    from jobfit.services.scan_verification import verify_scan_jobs
    from jobfit.services.source_onboarding import required_opportunities

    added = existing = skipped = 0
    for candidate in DEFAULT_SOURCES:
        normalized_identifier = _normalize_source_identifier(
            candidate.source_type, candidate.source_identifier
        )
        known = session.scalar(
            select(JobSource).where(
                JobSource.source_type == candidate.source_type,
                JobSource.source_identifier == normalized_identifier,
            )
        )
        if known is not None:
            existing += 1
            continue

        proposed = JobSource(
            company_name=candidate.company_name,
            source_type=candidate.source_type,
            source_identifier=normalized_identifier,
            careers_url=candidate.careers_url,
            enabled=True,
        )
        try:
            connector = build_connector(
                candidate.source_type, timeout_seconds=timeout_seconds
            )
            fetched = connector.fetch_jobs(
                source_identifier=normalized_identifier,
                company_name=candidate.company_name,
            )
            verified = verify_scan_jobs(proposed, fetched)
            if not required_opportunities(verified):
                skipped += 1
                continue
        except Exception:
            skipped += 1
            continue

        add_source(
            session,
            company_name=candidate.company_name,
            source_type=candidate.source_type,
            source_identifier=normalized_identifier,
            careers_url=candidate.careers_url,
        )
        added += 1
    return added, existing, skipped


def _normalize_source_identifier(source_type: str, source_identifier: str) -> str:
    raw_identifier = source_identifier.strip()
    if source_type in {
        SourceType.GREENHOUSE.value,
        SourceType.LEVER.value,
        SourceType.ASHBY.value,
    }:
        return raw_identifier.lower()
    return raw_identifier


def update_source(
    session: Session,
    *,
    source_id: int,
    company_name: str,
    source_type: str,
    source_identifier: str,
    careers_url: str | None,
    enabled: bool,
) -> JobSource:
    source = session.get(JobSource, source_id)
    if source is None:
        raise ValueError("Source not found")

    allowed = {item.value for item in SourceType if item != SourceType.BROWSER_IMPORT}
    if source_type not in allowed:
        raise ValueError(f"Unsupported source type: {source_type}")

    company = company_name.strip()
    raw_identifier = source_identifier.strip()
    if not company:
        raise ValueError("Company name is required")
    if not raw_identifier:
        raise ValueError("Source identifier is required")
    normalized_identifier = _normalize_source_identifier(source_type, raw_identifier)

    duplicate = session.scalar(
        select(JobSource).where(
            JobSource.id != source_id,
            JobSource.source_type == source_type,
            JobSource.source_identifier == normalized_identifier,
        )
    )
    if duplicate is not None:
        raise ValueError("Another source already uses that type and identifier")

    source.company_name = company
    source.source_type = source_type
    source.source_identifier = normalized_identifier
    source.careers_url = (careers_url or "").strip() or None
    source.enabled = bool(enabled)
    session.commit()
    session.refresh(source)
    return source


def set_source_enabled(session: Session, *, source_id: int, enabled: bool) -> JobSource:
    source = session.get(JobSource, source_id)
    if source is None:
        raise ValueError("Source not found")
    source.enabled = enabled
    session.commit()
    session.refresh(source)
    return source


def delete_source_preserving_applications(session: Session, *, source_id: int) -> tuple[int, int]:
    """Delete a monitored source while preserving jobs with application records."""
    source = session.get(JobSource, source_id)
    if source is None:
        raise ValueError("Source not found")
    if source.source_type == SourceType.BROWSER_IMPORT.value:
        raise ValueError("Local import and archive sources cannot be deleted")

    jobs = list(session.scalars(select(Job).where(Job.source_id == source_id)).all())
    tracked_ids = set(
        session.scalars(
            select(Application.job_id).where(
                Application.job_id.in_([job.id for job in jobs] or [-1])
            )
        ).all()
    )
    tracked_jobs = [job for job in jobs if job.id in tracked_ids]
    untracked_jobs = [job for job in jobs if job.id not in tracked_ids]

    if tracked_jobs:
        archive = session.scalar(
            select(JobSource).where(
                JobSource.source_type == SourceType.BROWSER_IMPORT.value,
                JobSource.source_identifier == "archived",
            )
        )
        if archive is None:
            archive = JobSource(
                company_name="Archived tracked jobs",
                source_type=SourceType.BROWSER_IMPORT.value,
                source_identifier="archived",
                careers_url=None,
                enabled=False,
            )
            session.add(archive)
            session.flush()

        for job in tracked_jobs:
            job.external_job_id = f"archived:{source.id}:{job.external_job_id}"[:255]
            job.source_id = archive.id

    session.flush()
    if untracked_jobs:
        session.execute(delete(Job).where(Job.id.in_([job.id for job in untracked_jobs])))
    session.execute(delete(ScanRun).where(ScanRun.source_id == source_id))
    session.execute(delete(JobSource).where(JobSource.id == source_id))
    session.commit()
    return len(tracked_jobs), len(untracked_jobs)
