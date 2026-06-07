"""
Stage 1 — Apollo.io: Find Lookalike Companies
===============================================
Uses Apollo.io as a drop-in replacement for Ocean.io.
1. Enrich the seed domain to learn its industry & size.
2. Search for companies in the same industry & size range.
"""

import requests

from config import Config
from models.data import Company
from utils import logger as log
from utils.helpers import retry, RateLimiter, deduplicate

_rate = RateLimiter(calls_per_second=1.5)

_HEADERS = {
    "Content-Type": "application/json",
    "Cache-Control": "no-cache",
}


def _auth_headers() -> dict:
    h = dict(_HEADERS)
    h["X-Api-Key"] = Config.APOLLO_API_KEY
    return h


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

@retry(max_retries=3, backoff=1.0)
def _enrich_organization(domain: str) -> dict:
    """GET /api/v1/organizations/enrich — fetch firmographics for *one* domain."""
    _rate.wait()
    url = f"{Config.APOLLO_BASE_URL}/api/v1/organizations/enrich"
    params = {"domain": domain}
    resp = requests.get(url, headers=_auth_headers(), params=params, timeout=15)
    resp.raise_for_status()
    return resp.json()


@retry(max_retries=3, backoff=1.5)
def _search_organizations(industry: str, employee_ranges: list[str],
                           page: int = 1, per_page: int = 25) -> dict:
    """POST /api/v1/organizations/search — find companies matching criteria."""
    _rate.wait()
    url = f"{Config.APOLLO_BASE_URL}/api/v1/organizations/search"
    payload = {
        "page": page,
        "per_page": per_page,
        "q_organization_keyword_tags": [industry] if industry else [],
        "organization_num_employees_ranges": employee_ranges,
    }
    resp = requests.post(url, headers=_auth_headers(), json=payload, timeout=15)
    resp.raise_for_status()
    return resp.json()


def _employee_range_bucket(count: int) -> list[str]:
    """Map an employee count to Apollo search range strings."""
    if count <= 10:
        return ["1,10", "11,20"]
    elif count <= 50:
        return ["11,20", "21,50"]
    elif count <= 200:
        return ["51,100", "101,200"]
    elif count <= 1000:
        return ["201,500", "501,1000"]
    elif count <= 5000:
        return ["1001,2000", "2001,5000"]
    else:
        return ["5001,10000"]


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def find_lookalikes(seed_domain: str) -> list[Company]:
    """
    Stage 1 entry point.
    Takes a seed domain, returns a de-duplicated list of lookalike companies.
    """
    log.info(f"Enriching seed domain: {seed_domain}")

    # Step 1 — Enrich the seed to learn its profile
    try:
        enrich_data = _enrich_organization(seed_domain)
    except Exception as e:
        log.error(f"Could not enrich seed domain: {e}")
        return []

    org = enrich_data.get("organization", {}) or {}
    seed_industry = ""
    if org.get("keywords"):
        seed_industry = org["keywords"][0]
    elif org.get("industry"):
        seed_industry = org["industry"]

    seed_employees = org.get("estimated_num_employees") or org.get("employee_count") or 100

    log.detail(f"Industry: {seed_industry or 'unknown'}")
    log.detail(f"Employees: ~{seed_employees}")

    emp_ranges = _employee_range_bucket(seed_employees)

    # Step 2 — Search for lookalikes
    log.info("Searching for lookalike companies...")
    companies: list[Company] = []
    try:
        result = _search_organizations(seed_industry, emp_ranges, page=1, per_page=25)
        accounts = result.get("accounts", []) or result.get("organizations", []) or []
        for acc in accounts:
            domain = (acc.get("primary_domain") or acc.get("domain") or acc.get("website_url") or "").strip().lower()
            # Remove protocol prefix
            domain = domain.replace("https://", "").replace("http://", "").rstrip("/")
            if not domain or domain == seed_domain.lower():
                continue
            companies.append(Company(
                domain=domain,
                name=acc.get("name", ""),
                industry=acc.get("industry", seed_industry),
                employee_count=acc.get("estimated_num_employees", 0),
                country=acc.get("country", ""),
            ))
    except Exception as e:
        log.error(f"Lookalike search failed: {e}")
        return []

    companies = deduplicate(companies, key=lambda c: c.domain.lower())
    return companies
