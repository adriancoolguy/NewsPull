# newsdigest

`newsdigest` is a hosted automated morning news briefing system. It runs on GitHub Actions around 6:00 AM America/New_York, collects configured RSS, Google News metadata, manual URLs, newsletter links, and API items, deduplicates related coverage, ranks stories against your interests, renders HTML and PDF artifacts, and emails the briefing to your inbox.

It is designed for legitimate access paths only. It does not bypass paywalls, DRM, CAPTCHAs, logins, bot protections, or publisher restrictions.

## What It Builds

- Scheduled GitHub Actions workflow with two UTC cron runs: `10:00 UTC` and `11:00 UTC`.
- Internal send-window guard that sends only during the local 6 AM New York hour for scheduled runs.
- `workflow_dispatch` manual trigger that bypasses the send-window check.
- Source connectors for RSS, Google News RSS, manual URL lists, optional IMAP newsletter ingestion, and simple JSON APIs.
- Deduplication and clustering for related stories.
- Interest-aware ranking tuned for AI, technology, startups, VC, business, markets, geopolitics, science, climate, health, culture, entertainment, Hollywood, media, essays, and newsletters.
- Local extractive summarization by default, with optional OpenAI summarization.
- HTML digest, email HTML/text, PDF generation, SQLite run storage, and artifact upload.
- Email delivery via SMTP, Resend, SendGrid, or console preview.

## Quick Start

```bash
cd newsdigest
python -m venv .venv
. .venv/Scripts/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
copy config.example.yaml config.yaml
copy sources.example.yaml sources.yaml
copy data\manual_urls.example.txt data\manual_urls.txt
copy .env.example .env
```

Edit `.env`, `config.yaml`, and `sources.yaml`.

Generate artifacts without sending:

```bash
newsdigest run --no-send --force
```

Send immediately from your machine:

```bash
newsdigest run --force
```

## GitHub Actions Setup

1. Create a private GitHub repository using the contents of this `newsdigest` directory as the repository root.
2. Copy `config.example.yaml` to `config.yaml` and `sources.example.yaml` to `sources.yaml`.
3. Configure repository secrets in GitHub: Settings -> Secrets and variables -> Actions.
4. Enable Actions for the repository.
5. Run `Daily Newsdigest` manually once from the Actions tab to verify delivery.

Required email secrets for SMTP:

```text
NEWSDIGEST_EMAIL_PROVIDER=smtp
NEWSDIGEST_EMAIL_TO=you@example.com
NEWSDIGEST_EMAIL_FROM=Newsdigest <digest@example.com>
NEWSDIGEST_SMTP_HOST=smtp.gmail.com
NEWSDIGEST_SMTP_PORT=587
NEWSDIGEST_SMTP_USERNAME=you@example.com
NEWSDIGEST_SMTP_PASSWORD=your-app-password
NEWSDIGEST_SMTP_STARTTLS=true
```

To send to multiple inboxes, put all recipients in the single `NEWSDIGEST_EMAIL_TO` secret separated by commas or semicolons:

```text
you@example.com, parent@example.com, friend@example.com
```

For Gmail or Outlook, use an app password or provider-approved SMTP credential. Do not use your normal account password.

Optional providers:

```text
NEWSDIGEST_EMAIL_PROVIDER=resend
NEWSDIGEST_RESEND_API_KEY=...
```

```text
NEWSDIGEST_EMAIL_PROVIDER=sendgrid
NEWSDIGEST_SENDGRID_API_KEY=...
```

Optional OpenAI summaries:

```text
OPENAI_API_KEY=...
NEWSDIGEST_OPENAI_MODEL=gpt-4.1-mini
```

If `OPENAI_API_KEY` is present, the app automatically uses OpenAI summaries even if `config.yaml` still says `provider: extractive`. Add `NEWSDIGEST_SUMMARIZER_PROVIDER=extractive` only if you want to force the free local summarizer despite having an API key configured.

OpenAI summaries produce richer story briefs with a category section, fuller summary, specific why-it-matters analysis, context, watch-next note, and source links. In the Actions log, look for:

```text
Using openai summarizer.
```

If you see `Using extractive summarizer`, GitHub does not have the `OPENAI_API_KEY` secret or `NEWSDIGEST_SUMMARIZER_PROVIDER` is forcing `extractive`.

## Schedule Behavior

GitHub Actions scheduled workflows use UTC cron syntax. The workflow runs at:

```yaml
- cron: "0 10 * * *"
- cron: "0 11 * * *"
```

That covers the 6:00 AM America/New_York hour in both daylight saving time and standard time. The app then checks local New York time using Python `zoneinfo`:

- If `GITHUB_EVENT_NAME=schedule`, it sends only when local time is in the 6 AM hour.
- If `GITHUB_EVENT_NAME=workflow_dispatch`, it sends immediately.
- If run locally, it sends immediately unless you use `--no-send`.

GitHub scheduled jobs can run late during busy periods, so delivery is best-effort around 6:00 AM rather than a hard real-time alarm.

References: [GitHub Actions workflow syntax](https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions), [manual workflow runs](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow), and [upload-artifact](https://github.com/actions/upload-artifact).

## Legal And Access Rules

This project intentionally avoids credentialed scraping.

- Do not put Harvard credentials, Harvard cookies, browser sessions, institutional tokens, SSO passwords, or library proxy credentials in GitHub Secrets.
- GitHub Actions runs remotely and will not have your campus-authenticated browser session.
- Premium sources should be configured through public RSS, public metadata, newsletters you receive, official APIs, or manual URLs.
- If full text is unavailable, the item is still included with title/snippet/metadata and marked as limited access.
- Summaries are grounded in available material and include source links.
- The app stores metadata, summaries, and links. It does not store or redistribute full copyrighted articles as a product feature.
- Keep request volume modest. The defaults cap items per source and fetch only a limited number of public pages per run.
- API keys are fine when they are for a legitimate service you control, such as OpenAI, Resend, SendGrid, a news API, or a dedicated newsletter inbox app password. Browser login cookies, Harvard SSO credentials, publisher passwords, and library proxy sessions are not fine to place in GitHub Secrets.

## Sources

Edit `sources.yaml` to add, remove, disable, or reweight feeds. Supported source kinds:

```yaml
kind: rss
kind: google_news
kind: manual_urls
kind: newsletter_email
kind: api
```

Substack publications usually expose RSS at `https://publication.substack.com/feed`, per [Substack support](https://support.substack.com/hc/en-us/articles/360038239391-Is-there-an-RSS-feed-for-my-publication). ScienceDaily publishes RSS feeds and terms notes on its [RSS page](https://www.sciencedaily.com/newsfeeds.htm). Ars Technica documents its feeds on its [RSS page](https://arstechnica.com/rss-feeds/).

For premium or Harvard-access publications, use public metadata and limited-access mode unless the publisher provides an official API or feed you are allowed to use.

The digest is sectioned automatically. Source `category` and `tags` help the system place stories into:

- AI & Technology
- Business & Markets
- World & Politics
- Science, Health & Climate
- Culture, Media & Entertainment
- Essays & Newsletters
- Premium & Limited Access

If a story lands in the wrong section, improve the source tags first.

Example generic JSON API source:

```yaml
- name: "Example News API"
  kind: "api"
  enabled: false
  url: "https://api.example.com/articles"
  category: "technology"
  tags: ["technology", "artificial intelligence"]
  headers:
    Authorization: "Bearer ${NEWSDIGEST_NEWS_API_KEY}"
  metadata:
    items_path: "articles"
```

The generic API connector expands `${ENV_VAR}` placeholders in `url` and `headers` from GitHub Secrets. For the example above, add one repository secret:

```text
NEWSDIGEST_NEWS_API_KEY=your-legitimate-api-token
```

The generic API connector works with public or token-authorized endpoints that return article-like JSON fields such as `title`, `url`, `summary`, and `published_at`. Add provider-specific API code before using authenticated publisher APIs that need custom signing or nonstandard token handling.

This is different from logging into FT/WSJ/Harvard in a browser. GitHub Actions can use legitimate API tokens and newsletter inbox app passwords, but it should not use personal login cookies or institutional browser sessions.

## Manual URLs

Copy `data/manual_urls.example.txt` to `data/manual_urls.txt` and paste one URL per line. This is useful for Harvard Library links, reading lists, or essays you want included. On GitHub Actions, only public URLs can be fetched. A campus-authenticated link may still appear as a limited-access pointer.

## Newsletter Email Ingestion

The IMAP connector is disabled by default. If enabled, configure:

```text
NEWSDIGEST_IMAP_HOST=imap.example.com
NEWSDIGEST_IMAP_USERNAME=newsletter-reader@example.com
NEWSDIGEST_IMAP_PASSWORD=app-password
NEWSDIGEST_IMAP_MAILBOX=INBOX
```

Use a dedicated mailbox or app password. Do not connect institutional SSO or Harvard credentials to GitHub Actions.

## Commands

```bash
newsdigest run --no-send --force
newsdigest run --force
newsdigest check-window
newsdigest validate-config
newsdigest list-sources
newsdigest health
```

Artifacts are written to `artifacts/latest/`:

- `digest.html`
- `digest.txt`
- `digest.pdf`
- `metadata.json`
- `console_email.txt` when using the console provider

Run metadata is stored in SQLite at `data/newsdigest.sqlite`.

## Optional Future Hosting Alternatives

GitHub Actions is implemented first because it is free, scheduled, Python-friendly, secret-aware, and supports artifacts plus manual dispatch.

Future alternatives:

- Render Cron Jobs: simple hosted cron jobs, usually cheap but not always free for persistent usage.
- Cloudflare Workers Cron Triggers: excellent for lightweight fetch and email/API workflows, but Python support and PDF generation are less natural.
- Supabase scheduled Edge Functions: useful if the digest later needs a hosted database and auth surface.
- Paid VPS or serverless function: more control and stronger scheduling, with a small monthly cost and more maintenance.

## Development

```bash
python -m pip install -e ".[dev]"
pytest
```

PDF generation tries WeasyPrint if installed:

```bash
python -m pip install -e ".[pdf]"
```

If WeasyPrint is unavailable, `newsdigest` falls back to ReportLab.
