#!/usr/bin/env python3
"""
Automated Outreach Pipeline — CLI Entry Point
===============================================
Usage:
    python main.py stripe.com

Runs a 4-stage cold outreach pipeline:
  Stage 1 (Apollo.io)  → Find lookalike companies
  Stage 2 (Prospeo)    → Find decision-makers
  Stage 3 (Eazyreach)  → Resolve LinkedIn → emails
  Stage 4 (Brevo)      → Send personalized outreach
"""

import argparse
import sys

from config import Config
from pipeline import apollo, prospeo, eazyreach, brevo
from utils import logger as log
from utils.helpers import save_results_csv


def main():
    # ── Parse CLI args ──────────────────────────────────────────────
    parser = argparse.ArgumentParser(
        description="Automated Cold Outreach Pipeline"
    )
    parser.add_argument(
        "domain",
        help="Seed company domain (e.g. stripe.com)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run stages 1-3 only; skip sending emails",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=3,
        help="Limit number of companies to search (default: 3 to stay under API limits)",
    )
    args = parser.parse_args()
    seed_domain = args.domain.strip().lower()

    # ── Validate config ─────────────────────────────────────────────
    missing = Config.validate()
    if missing:
        log.error(f"Missing API keys in .env: {', '.join(missing)}")
        log.info("Copy .env.example → .env and fill in your keys")
        sys.exit(1)

    # ── Banner ──────────────────────────────────────────────────────
    log.banner(seed_domain)

    # ── STAGE 1 — Apollo.io (Lookalike Companies) ───────────────────
    log.stage_start(1, 4, "🔍 Finding lookalike companies via Apollo.io...")
    companies = apollo.find_lookalikes(seed_domain)
    if not companies:
        log.error("No lookalike companies found. Exiting.")
        sys.exit(1)
    log.success(f"Found {len(companies)} lookalike companies")
    for c in companies[:5]:
        log.detail(f"{c.name or c.domain} — {c.industry}")
    if len(companies) > 5:
        log.detail(f"... and {len(companies) - 5} more")
    print()

    # ── STAGE 2 — Prospeo (Decision-Makers) ─────────────────────────
    target_companies = companies[:args.limit] if args.limit > 0 else companies
    log.stage_start(2, 4, f"👥 Finding decision-makers via Prospeo (searching top {len(target_companies)} companies)...")
    contacts = prospeo.find_contacts(target_companies)
    if not contacts:
        log.error("No decision-makers found. Exiting.")
        sys.exit(1)
    log.success(f"Found {len(contacts)} decision-makers across {len(target_companies)} companies")
    print()

    # ── STAGE 3 — Eazyreach (Resolve Emails) ────────────────────────
    log.stage_start(3, 4, "📧 Resolving emails via Eazyreach...")
    enriched = eazyreach.resolve_emails(contacts)
    if not enriched:
        log.error("Could not resolve any emails. Exiting.")
        sys.exit(1)
    log.success(f"Resolved {len(enriched)} verified emails ({len(contacts) - len(enriched)} unresolvable)")
    print()

    # ── DRY RUN EXIT ────────────────────────────────────────────────
    if args.dry_run:
        csv_path = save_results_csv(enriched, [], seed_domain)
        log.info(f"Dry-run complete. Results saved to {csv_path}")
        sys.exit(0)

    # ── STAGE 4 — Brevo (Send Outreach) ─────────────────────────────
    log.stage_start(4, 4, "📬 Sending outreach via Brevo...")

    # Safety checkpoint
    if not brevo.show_checkpoint(enriched):
        log.warning("Aborted by user. No emails sent.")
        csv_path = save_results_csv(enriched, [], seed_domain)
        log.info(f"Contact list saved to {csv_path}")
        sys.exit(0)

    print()
    results = brevo.send_outreach(enriched)

    sent = sum(1 for r in results if r.email_sent)
    failed = sum(1 for r in results if not r.email_sent)
    log.success(f"{sent}/{len(results)} emails sent successfully")

    # ── Save results ────────────────────────────────────────────────
    csv_path = save_results_csv(enriched, results, seed_domain)
    log.final_summary(sent, failed, csv_path)


if __name__ == "__main__":
    main()
