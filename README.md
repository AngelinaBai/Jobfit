# JobFit v0.9.1

Created by **Angelina Bai**.

JobFit is a local job-discovery and application-tracking system. It collects public job postings, ranks them against a personalized early-career profile, and stores job-search progress in PostgreSQL.

## v0.9.1 highlights

- **Freshness-first ranking:** postings within 24 hours rank ahead of those within 3 days, then 7 days; personalized fit orders jobs within each group. The default feed covers 7 days, with optional 30- and 90-day views. Missing posting dates rank last and are labeled as unavailable. Discovery time only limits the window for undated jobs.
- **Balanced career tracks:** every recommendation is classified as Tech, Quant, or Adjacent, with dedicated filters and a combined default view.
- **Broader opportunity set:** additional verified startup, mid-sized technology, and quantitative-firm sources expand beyond large employers.
- **Verified source onboarding:** JobFit extracts and validates individual jobs before a source enters the watchlist; zero results are reported as inconclusive rather than successful.

## v0.8.1 foundation

- **Rendered public listings:** host-aware extraction for Jane Street, Google Careers, Meta Careers, and Riot Games.
- **Stable job identity:** public listing URLs provide durable external IDs and prevent duplicate desktop/mobile cards.
- **Safer generic fallback:** recognized listing cards are used before bounded detail-page crawling, avoiding unrelated navigation pages and false jobs.

- **Separate Applications page:** job discovery and application tracking are now distinct workflows.
- **Manual application entry:** record applications from LinkedIn, Handshake, referrals, recruiters, or any job JobFit did not discover.
- **Automatic workflow transition:** once a discovered job is marked Applied, Assessment, Interview, Offer, Rejected, or Withdrawn, it disappears from the Jobs page and remains in Applications.
- **Saved jobs stay discoverable:** Saved postings remain on Jobs with a Saved badge.
- **Not interested:** dismiss any unwanted posting from recommendations without deleting its source or job record; rescans keep it dismissed.
- **Application tracker:** filter by company/role/status, update status, resume version, and notes, and reopen the original posting.
- **Application metrics:** total tracked, applied, assessments, interviews, offers, and rejected counts.
- **Company Watchlist:** paste a public company career-page URL and let JobFit detect supported ATS sources or use its rendered-page fallback.
- **Source management:** edit, enable or disable, rescan, and safely delete monitored sources. Deletion preserves tracked jobs in a local archive source.
- **Preferred regions:** United States, China, and Singapore remain in scope.
- **Experience-aware ranking:** stated experience requirements lower a job's score but never exclude it by themselves, including when they appear under preferred qualifications.
- **Hard eligibility checks:** PhD-required roles and clearly mid/senior titles are excluded from default recommendations.

## Upgrade

From the project directory:

```bash
source .venv/bin/activate
python -m pip install -e '.[dev]'
python -m playwright install chromium
set -a
source .env
set +a
pytest
jobfit-web
```

Your existing PostgreSQL jobs and applications are preserved.

## Public portfolio deployment

JobFit can be hosted without a paid plan by combining GitHub, Render, and Neon.
The included configuration uses:

- a free Docker-based Render web service with a `/healthz` health check;
- a free Neon serverless PostgreSQL database;
- a manually triggered GitHub Actions workflow that refreshes public sources; and
- production public mode with administrator authentication for private data and
  every write operation.

In public mode, visitors can browse live job recommendations and matching
explanations. They cannot view Applications, manage sources, import jobs, save or
dismiss listings, or start scans. Use the **Admin** link and the credentials set
in Render to access those controls.

### Deploy from GitHub

1. Create a free Neon project and copy its pooled PostgreSQL connection string.
   Keep this value private.
2. In GitHub, open **Settings → Secrets and variables → Actions**, create a
   repository secret named `DATABASE_URL`, and paste the Neon connection string.
3. In Render, choose **New → Blueprint**, connect this GitHub repository, and
   select `render.yaml`.
4. When prompted, paste the same Neon connection string for `DATABASE_URL` and
   enter a long unique `ADMIN_PASSWORD`. Keep `ADMIN_USERNAME=admin`, or change
   it in Render after provisioning. The Blueprint should show one **Free** web
   service and no Render database or cron service.
5. In GitHub, open **Actions → Refresh Job Listings → Run workflow** to populate
   the database immediately. The workflow safely seeds the built-in public source
   catalog on a new database. Future scans run only when manually triggered.
6. After Render finishes deploying, open its URL and add it to the GitHub
   repository description and your résumé.

GitHub Actions runs the complete test suite for pushes and pull requests. Render
deploys only after those checks pass. A free Render service sleeps after a period
without traffic, so its first page load may take about a minute; the data remains
in Neon while the web service sleeps.

### Production environment variables

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | Private Neon PostgreSQL connection string, set in both Render and GitHub Actions. |
| `PUBLIC_MODE=true` | Enables the public read-only/private-admin boundary. |
| `ADMIN_USERNAME` | Username for private features. |
| `ADMIN_PASSWORD` | Required secret; never commit it. |
| `HTTP_TIMEOUT_SECONDS` | Bounded timeout for public connector requests. |

The public database starts empty. Migrating local job/application history is
optional, but personal application records should not be copied into a public
portfolio deployment unless the administrator boundary has been reviewed and
tested first.

## Web workflow

### Local data refresh

The hosted website runs independently of this Mac. You do not need to start the
local server to use the website. To open the local interface, run `jobfit-web`
with `.env` loaded and visit `http://127.0.0.1:8000`.

The local database can receive a one-way refresh of hosted sources, listings,
applications (including notes and résumé versions), and scan history:

```bash
.venv/bin/python scripts/sync_from_cloud.py
```

This command reads `DATABASE_URL` (local) and `CLOUD_DATABASE_URL` (hosted) from
the ignored `.env`. It requires Docker with `jobfit-postgres-1` running, internet
access, and the PostgreSQL 18 Docker image. It first backs up both databases into
timestamped directories under `archives/backups/`, restores the dumps into
separate verification databases, and checks all four table counts before
merging. After a successful sync without conflicts, it removes only those
temporary verification databases; the timestamped backup files are retained.
It never deletes local-only records or writes back to the hosted
database. Newer hosted application edits replace older copies; equal-time
differences and newer local edits are preserved and reported for reconciliation.
Changes made locally are not automatically sent to the website.

A Codex task refresh is scheduled every six hours on this Mac. The local web
server can remain stopped, but the Mac, Docker, and Codex scheduler must be
available for refreshes to run. Use the command above for an immediate refresh.
Verification counts and conflicts are recorded in each backup's
`verification.json` and `sync-report.json`. Backups contain private data and
must remain ignored by Git.

Start JobFit:

```bash
jobfit-web
```

Open `http://127.0.0.1:8000`.

### Jobs

Use the Jobs page to discover and evaluate postings. Each card has:

- Open application
- Save
- Mark applied

When you click **Mark applied**, the job moves out of discovery and into the Applications page.

### Applications

Open `http://127.0.0.1:8000/applications` or click **Applications** in the navigation.

You can manually enter:

- Company
- Job title
- Location
- Job URL
- Status
- Application date
- Source
- Resume used
- Notes

Manual applications are stored in the tracker but do not appear as search recommendations.

## Automatic career-page discovery

Under **Company Watchlist**, enter a company name and public careers URL. JobFit detects Greenhouse, Lever, and Ashby where possible and uses a Playwright-rendered public-page fallback for JavaScript-heavy sites.

JobFit does not bypass logins, CAPTCHAs, MFA, or access controls.

## Tests

```bash
pytest
```

Current release: **73 tests passing**.

## License

MIT License. Copyright (c) 2026 Angelina Bai.
