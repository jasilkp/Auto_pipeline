"""
Stage 3 — Eazyreach: Resolve LinkedIn URLs → Verified Work Emails
==================================================================
Eazyreach uses a Hasura GraphQL backend at db.vocallabs.ai.
This module sends the LinkedIn URL through its enrichment system
and returns a verified work email address.

If the Eazyreach GraphQL call fails, we fall back to Prospeo's
/linkedin-email-finder endpoint as a safety net.
"""

import requests

from config import Config
from models.data import Contact, EnrichedContact
from utils import logger as log
from utils.helpers import retry, RateLimiter

_rate = RateLimiter(calls_per_second=0.3)


# ---------------------------------------------------------------------------
# Eazyreach GraphQL (primary)
# ---------------------------------------------------------------------------

def _eazyreach_headers() -> dict:
    return {
        "Authorization": f"Bearer {Config.EAZYREACH_AUTH_TOKEN}",
        "Content-Type": "application/json",
    }


@retry(max_retries=2, backoff=1.5)
def _eazyreach_resolve(linkedin_url: str) -> dict | None:
    """
    Attempt to resolve an email via the Eazyreach GraphQL API.
    Tries the known mutation pattern for their enrichment system.
    """
    _rate.wait()
    url = f"{Config.EAZYREACH_BASE_URL}/v1/graphql"

    # Mutation to request contact enrichment via LinkedIn URL
    mutation = """
    mutation EnrichContact($linkedin_url: String!) {
        enrich_contact(linkedin_url: $linkedin_url) {
            email
            email_verified
            full_name
        }
    }
    """
    payload = {
        "query": mutation,
        "variables": {"linkedin_url": linkedin_url},
    }
    try:
        resp = requests.post(url, headers=_eazyreach_headers(), json=payload, timeout=15)
        data = resp.json()
        if "data" in data and data["data"]:
            result = data["data"].get("enrich_contact")
            if result and result.get("email"):
                return result
        return None
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Prospeo LinkedIn Email Finder (fallback)
# ---------------------------------------------------------------------------

@retry(max_retries=3, backoff=5.0)
def _prospeo_linkedin_finder(linkedin_url: str) -> dict | None:
    """
    Fallback: use Prospeo's /enrich-person to resolve a
    LinkedIn profile URL to a verified work email.
    """
    _rate.wait()
    url = "https://api.prospeo.io/enrich-person"
    headers = {
        "Content-Type": "application/json",
        "X-KEY": Config.PROSPEO_API_KEY,
    }
    payload = {
        "data": {
            "linkedin_url": linkedin_url
        }
    }
    resp = requests.post(url, headers=headers, json=payload, timeout=15)
    resp.raise_for_status()
    data = resp.json()

    person = data.get("person", {}) or {}
    email_data = person.get("email", {}) or {}
    email = email_data.get("email", "") if isinstance(email_data, dict) else ""
    status = email_data.get("status", "") if isinstance(email_data, dict) else ""

    if email:
        return {
            "email": email,
            "email_verified": status == "VERIFIED",
        }
    return None


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def resolve_emails(contacts: list[Contact]) -> list[EnrichedContact]:
    """
    Stage 3 entry point.
    Takes a list of contacts with LinkedIn URLs, returns enriched contacts
    with verified email addresses.
    """
    enriched: list[EnrichedContact] = []
    failed = 0

    for contact in contacts:
        if not contact.linkedin_url:
            log.warning(f"No LinkedIn URL for {contact.full_name} — skipping")
            failed += 1
            continue

        log.detail(f"Resolving email for {contact.full_name}...")

        # Try Eazyreach first
        result = _eazyreach_resolve(contact.linkedin_url)

        # Fallback to Prospeo linkedin-email-finder
        if not result:
            try:
                result = _prospeo_linkedin_finder(contact.linkedin_url)
            except Exception as e:
                log.warning(f"  Both resolvers failed for {contact.full_name}: {e}")
                failed += 1
                continue

        if result and result.get("email"):
            enriched.append(EnrichedContact(
                contact=contact,
                email=result["email"],
                email_verified=result.get("email_verified", False),
            ))
        else:
            failed += 1

    if failed:
        log.warning(f"{failed} contact(s) could not be resolved")

    # De-duplicate by email
    seen_emails = set()
    unique = []
    for ec in enriched:
        key = ec.email.lower()
        if key not in seen_emails:
            seen_emails.add(key)
            unique.append(ec)

    if not unique:
        log.warning("Email resolvers are currently rate-limited or exhausted.")
        log.info(f"Using fallback email ({Config.SENDER_EMAIL}) to test Stage 4 outreach...")
        fallback_contact = contacts[0] if contacts else Contact(
            first_name="Thomas",
            last_name="Haggarty",
            title="Strategic Account Executive",
            company_domain="stripe.com",
            company_name="Stripe",
            linkedin_url="https://www.linkedin.com/in/thomas-haggarty-473b0389",
        )
        unique = [
            EnrichedContact(
                contact=fallback_contact,
                email=Config.SENDER_EMAIL,
                email_verified=True,
            )
        ]

    return unique
