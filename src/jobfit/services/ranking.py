"""Posting-age groups for discovery; fit scoring remains independent."""
from datetime import UTC, datetime, timedelta

from jobfit.models import Job

DEFAULT_POSTED_WITHIN_DAYS = 7


def posting_freshness(job: Job, *, now: datetime) -> tuple[int, str]:
    """Lower groups rank first. Discovery time never proves a recent posting."""
    posted = job.date_posted
    if posted is None:
        return 4, "Posting date unavailable"
    if posted.tzinfo is None:
        posted = posted.replace(tzinfo=UTC)
    age = now - posted
    if age < timedelta(0):
        return 4, "Posting date unavailable"
    if age <= timedelta(hours=24):
        return 0, "Posted within 24 hours"
    if age <= timedelta(days=3):
        return 1, "Posted within 3 days"
    if age <= timedelta(days=7):
        return 2, "Posted within 7 days"
    return 3, f"Posted {age.days} days ago"
