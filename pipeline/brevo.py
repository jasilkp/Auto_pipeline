"""
Stage 4 — Brevo: Send Personalized Outreach Emails
====================================================
Uses Brevo's Transactional Email API to send a personalized
cold outreach email to each enriched contact.
"""

import requests

from config import Config
from models.data import EnrichedContact, OutreachResult
from utils import logger as log
from utils.helpers import retry, RateLimiter

_rate = RateLimiter(calls_per_second=5.0)


def _auth_headers() -> dict:
    return {
        "api-key": Config.BREVO_API_KEY,
        "Content-Type": "application/json",
        "Accept": "application/json",
    }


# ---------------------------------------------------------------------------
# Email copy generator
# ---------------------------------------------------------------------------

def _generate_email_subject(contact: EnrichedContact) -> str:
    """Generate a personalized subject line."""
    return f"Quick idea for {contact.company_name or contact.company_domain}"


def _generate_email_body(contact: EnrichedContact, sender_name: str) -> str:
    """
    Generate a short, human-sounding cold outreach email.
    Personalized with the contact's name, title, and company.
    """
    first = contact.contact.first_name or contact.full_name.split()[0]
    company = contact.company_name or contact.company_domain

    body = f"""Hi {first},

I came across {company} and was impressed by what your team is building. As {contact.title}, you're likely always looking for ways to move faster without adding headcount.

We've helped teams like yours automate parts of their outreach and lead pipeline — saving 10-15 hours a week for sales and ops teams.

Would you be open to a quick 15-minute call this week to see if there's a fit?

No pressure either way — happy to share a case study instead if that's easier.

Best,
{sender_name}
{Config.SENDER_EMAIL}"""

    return body


# ---------------------------------------------------------------------------
# Brevo API call
# ---------------------------------------------------------------------------

@retry(max_retries=2, backoff=1.0)
def _send_email(to_email: str, to_name: str, subject: str,
                html_content: str) -> dict:
    """Send a single transactional email via Brevo."""
    _rate.wait()
    url = f"{Config.BREVO_BASE_URL}/smtp/email"
    payload = {
        "sender": {
            "name": Config.SENDER_NAME,
            "email": Config.SENDER_EMAIL,
        },
        "to": [
            {
                "email": to_email,
                "name": to_name,
            }
        ],
        "subject": subject,
        "htmlContent": f"<html><body><pre style='font-family: Arial, sans-serif; font-size: 14px; line-height: 1.6;'>{html_content}</pre></body></html>",
    }
    resp = requests.post(url, headers=_auth_headers(), json=payload, timeout=15)
    resp.raise_for_status()
    return resp.json()


# ---------------------------------------------------------------------------
# Safety checkpoint
# ---------------------------------------------------------------------------

def show_checkpoint(contacts: list[EnrichedContact]) -> bool:
    """
    Display a safety checkpoint before sending emails.
    Returns True if the user confirms, False otherwise.
    """
    log.checkpoint_banner(len(contacts))

    subject = _generate_email_subject(contacts[0])
    body = _generate_email_body(contacts[0], Config.SENDER_NAME)
    print(f"  📧 Subject preview: \"{subject}\"")
    print(f"  ──────────────────────────────────────")
    for line in body.split("\n")[:6]:
        print(f"    {line}")
    print(f"    ...")
    print()

    print(f"  Recipients ({len(contacts)}):")
    for i, ec in enumerate(contacts[:5]):
        print(f"    {i+1}. {ec.full_name} ({ec.title}, {ec.company_name}) → {ec.email}")
    if len(contacts) > 5:
        print(f"    ... and {len(contacts) - 5} more")
    print()

    answer = input(f"  Send to all {len(contacts)} contacts? (yes/no): ").strip().lower()
    return answer in ("yes", "y")


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def send_outreach(contacts: list[EnrichedContact]) -> list[OutreachResult]:
    """
    Stage 4 entry point.
    Sends personalized outreach emails to all enriched contacts.
    """
    results: list[OutreachResult] = []

    for ec in contacts:
        subject = _generate_email_subject(ec)
        body = _generate_email_body(ec, Config.SENDER_NAME)

        try:
            resp = _send_email(ec.email, ec.full_name, subject, body)
            results.append(OutreachResult(
                enriched_contact=ec,
                email_sent=True,
                message_id=resp.get("messageId", ""),
            ))
            log.detail(f"✓ Sent to {ec.email}")
        except Exception as e:
            results.append(OutreachResult(
                enriched_contact=ec,
                email_sent=False,
                error=str(e),
            ))
            log.warning(f"Failed to send to {ec.email}: {e}")

    return results
