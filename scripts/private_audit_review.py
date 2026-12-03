"""Read-only controller handoff of technical audit recommendations.

Uses the exact existing verified batch and private audit readback. No new
discovery, site visits, provider calls, commercial scores, offers or writes.
Only evidence-backed technical review actions, never a confirmed sales need.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
import json
import os
import re

from lead_batch_technical import CHECKER, HEADERS, select_verified, technical_review

MAX_AGE = timedelta(hours=24)
MAX_ROWS = 10000


def review_batch(records, audits, run_id, *, now=None):
    if (not re.fullmatch(r"[0-9]{1,20}", str(run_id)) or
            not isinstance(records, list) or not 1 <= len(records) <= 1000 or
            not isinstance(audits, list) or not audits or
            audits[0] != list(HEADERS) or len(audits) > MAX_ROWS):
        raise RuntimeError("review_source_invalid")
    now = now or datetime.now(timezone.utc)
    expected = {r["record_key"]: r["source_sha256"] for r in records}
    if len(expected) != len(records):
        raise RuntimeError("review_duplicate_source")
    selected = {}
    for row in audits[1:]:
        if not isinstance(row, list) or len(row) != len(HEADERS):
            raise RuntimeError("review_audit_shape_invalid")
        if row[0] != str(run_id) or row[3] != CHECKER:
            continue
        key, sha = row[1:3]
        if key in selected or expected.get(key) != sha:
            raise RuntimeError("review_audit_binding_invalid")
        selected[key] = row
    if set(selected) != set(expected):
        raise RuntimeError("review_audit_incomplete")
    results = {}
    for key, row in selected.items():
        try:
            stamp = datetime.fromisoformat(row[4].replace("Z", "+00:00"))
            if stamp.tzinfo is None or not timedelta(0) <= now - stamp <= MAX_AGE:
                raise ValueError("stale")
            facts = json.loads(row[6])
            actions = technical_review(row[5], facts)
        except (ValueError, TypeError, AttributeError):
            actions = ("NEEDS_EVIDENCE",)
        results[key] = {"actions": actions,
                        "source_sha256": expected[key],
                        "sales_opportunity": "NIET_BEWEZEN",
                        "contact_status": "CONTACT_REVIEW_REQUIRED"}
    return results


def load_and_review(run_id, goal, *, session=None):
    from approved_handoff import _read_history
    from fast_website_evidence import _read
    from no_website_priority import _read as read_tab
    from private_candidate_handoff import SHEET_ID
    from registry_readonly import authorized_session
    conn = session if session is not None else authorized_session()
    base = "https://sheets.googleapis.com/v4/spreadsheets/" + SHEET_ID
    records = select_verified(_read_history(conn, base),
                              _read(conn, "WebsiteEvidence!A1:N2200"),
                              str(run_id), goal)
    audits = read_tab(conn, base, "OpportunityAudits!A1:G10000")
    result = review_batch(records, audits, run_id)
    return {"reviewed": len(result),
            "actions": dict(Counter(action for row in result.values()
                                    for action in row["actions"])),
            "website_search": "NOT_RUN", "google_profile": "NOT_RUN",
            "chatgpt_profile": "NOT_RUN", "provider_calls": 0,
            "sheet_writes": 0, "production_go": False}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--run-id", required=True)
    p.add_argument("--goal", required=True, type=int)
    args = p.parse_args(argv)
    if os.getenv("CI") or os.getenv("GITHUB_ACTIONS"):
        print("PRIVATE_AUDIT_REVIEW=NOT_RUN")
        return 2
    try:
        print(json.dumps(load_and_review(args.run_id, args.goal), sort_keys=True))
        return 0
    except Exception:
        print("PRIVATE_AUDIT_REVIEW=BLOCKED")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
