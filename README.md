# Automated Outreach Pipeline

A fully automated cold-outreach pipeline that takes a single company domain and runs 4 stages end-to-end — zero manual steps after the initial input.

```
company.domain → Apollo.io → Prospeo → Eazyreach → Brevo → Emails Sent
```

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure API keys
cp .env.example .env
# Edit .env with your actual API keys

# 3. Run the pipeline
python main.py stripe.com
```

## How It Works

| Stage | Tool | Input | Output |
|-------|------|-------|--------|
| 1 | **Apollo.io** | Seed domain | Lookalike company domains |
| 2 | **Prospeo** | Company domains | C-suite / VP contacts + LinkedIn URLs |
| 3 | **Eazyreach** | LinkedIn URLs | Verified work email addresses |
| 4 | **Brevo** | Contacts + emails | Personalized outreach emails sent |

> Every stage's output is the next stage's input. No human touches the data in between.

## Safety Checkpoint

Before Stage 4 fires, the CLI pauses and shows:
- Total contacts found
- Preview of the email copy
- List of recipient emails

You must confirm before any emails are sent.

## Project Structure

```
├── main.py              # CLI entry point (run this)
├── config.py            # Environment loader & validator
├── pipeline/
│   ├── apollo.py        # Stage 1: Lookalike companies
│   ├── prospeo.py       # Stage 2: Decision-makers
│   ├── eazyreach.py     # Stage 3: Email resolution
│   └── brevo.py         # Stage 4: Send outreach
├── models/
│   └── data.py          # Data models (Company, Contact, etc.)
├── utils/
│   ├── logger.py        # Colored terminal output
│   └── helpers.py       # Retry, rate-limit, CSV export
├── output/              # CSV results per run
├── .env.example         # API key template
├── requirements.txt     # Python dependencies
└── README.md            # This file
```

## Configuration

Create a `.env` file from the template:

```bash
cp .env.example .env
```

Required keys:

| Key | Source |
|-----|--------|
| `APOLLO_API_KEY` | [apollo.io](https://app.apollo.io) → Settings → API |
| `PROSPEO_API_KEY` | [app.prospeo.io/api](https://app.prospeo.io/api) |
| `EAZYREACH_AUTH_TOKEN` | [studio.eazyreach.app](https://studio.eazyreach.app) → Browser DevTools → Application → Local Storage |
| `BREVO_API_KEY` | [app.brevo.com](https://app.brevo.com) → Settings → SMTP & API |
| `SENDER_EMAIL` | Your authenticated domain email (e.g. hello@yourdomain.com) |
| `SENDER_NAME` | Your display name |

## CLI Options

```bash
# Full pipeline (all 4 stages)
python main.py stripe.com

# Dry run (stages 1-3 only, no emails sent)
python main.py stripe.com --dry-run
```

## Error Handling

- Missing contacts at any stage → logged and skipped, pipeline continues
- Rate limits → automatic retry with exponential backoff
- Partial failures → do not crash the run; results saved to CSV
- Invalid domains → graceful error message and exit

## Domain Setup (Required for Brevo)

1. Get a domain (via GitHub Student Pack or Namecheap)
2. Sign up for Brevo and configure your domain (SPF, DKIM, DMARC DNS records)
3. Create a sender email (e.g. `hello@yourdomain.com`)

## Demo

Record using [explaino.app](https://explaino.app):
1. Run `python main.py <domain>` and show all 4 stages executing
2. Show the safety checkpoint and email preview
3. Walk through the code structure
