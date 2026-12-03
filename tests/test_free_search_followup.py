"""Synthetic tests for shared technical preparation; no search provider."""
import copy
from datetime import datetime, timedelta, timezone
import json
import unittest
from private_audit_review import review_batch, technical_review
from lead_batch_technical import CHECKER, HEADERS
NOW = datetime(2026, 11, 30, 12, tzinfo=timezone.utc)


def facts(**kwargs):
    return {"http_status": 200, "html_truncated": False, "title_present": True,
            "meta_description_present": True, "indexability_blockers": [],
            "technical_warnings": [], **kwargs}


class TechnicalReviewTests(unittest.TestCase):
    def test_recommend_only_observed_technical_actions(self):
        self.assertEqual(technical_review("BEVESTIGD", facts(title_present=False)),
                         ("SEO_METADATA_REVIEW",))
        self.assertEqual(technical_review("BEVESTIGD", facts(
            technical_warnings=["canonical wijst niet naar de uiteindelijke pagina-URL"])),
            ("SEO_CANONICAL_REVIEW",))
        self.assertEqual(technical_review("BEVESTIGD", facts(
            structured_data_types=[], advertising_tag_evidence={"status": "OBSERVED"})),
            ("NO_TECHNICAL_NEED_PROVEN",))
        self.assertEqual(technical_review("BEVESTIGD", facts(indexability_blockers=["noindex"])),
                         ("SEO_INDEXABILITY_REVIEW",))

    def test_failed_truncated_or_malformed_audits_never_create_actions(self):
        for status, data in [("NOT_RUN", facts(title_present=False)),
                             ("NIET_VERIFIEERBAAR", facts(title_present=False)),
                             ("BEVESTIGD", facts(html_truncated=True, title_present=False)),
                             ("BEVESTIGD", facts(title_present="false")),
                             ("BEVESTIGD", {}), ("BEVESTIGD", facts(technical_warnings=[None]))]:
            self.assertEqual(technical_review(status, data), ("NEEDS_EVIDENCE",))

    def test_exact_readback_and_stale_audit(self):
        records = [{"record_key": "Approved:fixture", "source_sha256": "fixture_hash"}]
        row = ["123", "Approved:fixture", "fixture_hash", CHECKER,
               NOW.isoformat(), "BEVESTIGD", json.dumps(facts(title_present=False))]
        got = review_batch(records, [list(HEADERS), row], "123", now=NOW)
        self.assertEqual(got["Approved:fixture"]["actions"], ("SEO_METADATA_REVIEW",))
        self.assertEqual(got["Approved:fixture"]["sales_opportunity"], "NIET_BEWEZEN")
        old = copy.copy(row)
        old[4] = (NOW - timedelta(days=2)).isoformat()
        got = review_batch(records, [list(HEADERS), old], "123", now=NOW)
        self.assertEqual(got["Approved:fixture"]["actions"], ("NEEDS_EVIDENCE",))

    def test_wrong_source_hash_duplicate_or_missing_blocks(self):
        records = [{"record_key": "Approved:fixture", "source_sha256": "fixture_hash"}]
        row = ["123", "Approved:fixture", "fixture_hash", CHECKER,
               NOW.isoformat(), "BEVESTIGD", json.dumps(facts())]
        mismatch = copy.copy(row)
        mismatch[2] = "different"
        for audits in [[list(HEADERS)], [list(HEADERS), mismatch],
                       [list(HEADERS), row, row]]:
            with self.assertRaises(RuntimeError):
                review_batch(records, audits, "123", now=NOW)
