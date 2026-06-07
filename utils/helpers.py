"""Shared helpers: retry decorator, rate limiter, CSV export."""

import csv
import os
import time
import functools
from datetime import datetime

from utils import logger as log


def retry(max_retries: int = 3, backoff: float = 1.0):
    """Decorator: retry a function with exponential backoff on exception."""
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            last_err = None
            for attempt in range(1, max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_err = e
                    if attempt < max_retries:
                        wait = backoff * (2 ** (attempt - 1))
                        log.warning(f"Attempt {attempt}/{max_retries} failed: {e}. Retrying in {wait:.1f}s...")
                        time.sleep(wait)
            log.error(f"All {max_retries} attempts failed: {last_err}")
            raise last_err
        return wrapper
    return decorator


class RateLimiter:
    """Simple rate limiter: enforces a minimum delay between calls."""

    def __init__(self, calls_per_second: float = 2.0):
        self._min_interval = 1.0 / calls_per_second
        self._last_call = 0.0

    def wait(self):
        now = time.time()
        elapsed = now - self._last_call
        if elapsed < self._min_interval:
            time.sleep(self._min_interval - elapsed)
        self._last_call = time.time()


def deduplicate(items: list, key=None) -> list:
    """Remove duplicates from a list while preserving order."""
    seen = set()
    result = []
    for item in items:
        k = key(item) if key else item
        if k not in seen:
            seen.add(k)
            result.append(item)
    return result


def save_results_csv(enriched_contacts, outreach_results, seed_domain: str) -> str:
    """Save pipeline results to a CSV file in the output/ directory."""
    os.makedirs("output", exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    clean_domain = seed_domain.replace(".", "_")
    filename = f"output/run_{timestamp}_{clean_domain}.csv"

    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "Name", "Title", "Company", "Domain",
            "Email", "Email Verified", "LinkedIn URL",
            "Email Sent", "Message ID", "Error"
        ])

        # Map outreach results by email for easy lookup
        result_map = {}
        if outreach_results:
            for r in outreach_results:
                result_map[r.enriched_contact.email.lower()] = r

        for ec in enriched_contacts:
            or_result = result_map.get(ec.email.lower())
            writer.writerow([
                ec.full_name,
                ec.title,
                ec.company_name,
                ec.company_domain,
                ec.email,
                ec.email_verified,
                ec.contact.linkedin_url,
                or_result.email_sent if or_result else "",
                or_result.message_id if or_result else "",
                or_result.error if or_result else "",
            ])

    return filename
