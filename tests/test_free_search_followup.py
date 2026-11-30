"""No-network fixtures for candidate search and private review."""
import copy
from datetime import datetime, timedelta, timezone
import json
import unittest
from unittest.mock import Mock, patch

from tavily_free_search import FreeTavily, SearchBlocked, free_remaining, main
from private_audit_review import review_batch, technical_review
from lead_batch_technical import CHECKER, HEADERS

KEY = "tvly-fictional_test"
NOW = datetime(2026, 11, 30, 12, tzinfo=timezone.utc)


def quota(**account):
    return {"account": {"current_plan": "Researcher", "plan_limit": 1000,
                        "plan_usage": 10, "paygo_limit": 0, "paygo_usage": 0, **account},
            "key": {"limit": 1000, "usage": 10}}


def response(*urls, credits=1):
    return {"usage": {"credits": credits},
            "results": [{"url": u, "content": "untrusted snippet"} for u in urls]}


class FreeSearchTests(unittest.TestCase):
    def test_free_limit_uses_minimum_remaining(self):
        q = quota(plan_usage=990)
        q["key"] = {"limit": 20, "usage": 19}
        self.assertEqual(free_remaining(q), 1)

    def test_unknown_paid_or_malformed_account_blocks(self):
        for q in [quota(current_plan="Project"), quota(paygo_limit=1),
                  quota(paygo_usage=1), quota(plan_limit=15000),
                  quota(plan_usage=True), quota(plan_usage=1001), {},
                  {"account": quota()["account"], "key": {"limit": None, "usage": 0}}]:
            with self.subTest(q=q), self.assertRaises(SearchBlocked):
                free_remaining(q)

    def test_basic_fixed_payload_and_hints_never_claim(self):
        transport = Mock(side_effect=[quota(),
            response("https://example.invalid/", "https://example.invalid/",
                     "http://127.0.0.1/", "https://user:pass@example.invalid/",
                     "https://facebook.com/example")])
        client = FreeTavily(KEY, limit=1, transport=transport)
        got = client.search("Fixture Delft website")
        self.assertEqual(got["urls"], ("https://example.invalid/", "https://facebook.com/example"))
        self.assertEqual(got["website_status"], "UNKNOWN")
        self.assertEqual(got["profile_status"], "UNKNOWN")
        self.assertEqual(client.credits_confirmed, 1)
        method = transport.call_args_list[1].args
        self.assertEqual(method[1:3], ("POST", "/search"))
        self.assertEqual(method[3]["search_depth"], "basic")
        self.assertIs(method[3]["auto_parameters"], False)
        self.assertIs(method[3]["include_raw_content"], False)
        self.assertIs(method[3]["include_usage"], True)
        with self.assertRaises(SearchBlocked):
            client.search("Fixture")
        self.assertEqual(transport.call_count, 2)

    def test_budget_empty_no_search(self):
        transport = Mock(return_value=quota(plan_usage=1000))
        client = FreeTavily(KEY, limit=1, transport=transport)
        with self.assertRaises(SearchBlocked):
            client.search("Fixture")
        self.assertEqual(transport.call_count, 1)
        self.assertEqual(client.attempts, 0)

    def test_failure_reserves_attempt_and_stops_no_retry(self):
        for bad in [SearchBlocked("provider_http_429"), response(credits=2),
                    {"usage": {"credits": True}, "results": []}, {}]:
            transport = Mock(side_effect=[quota(), bad])
            client = FreeTavily(KEY, limit=2, transport=transport)
            with self.assertRaises(SearchBlocked):
                client.search("Fixture")
            with self.assertRaises(SearchBlocked):
                client.search("Fixture")
            self.assertTrue(client.stopped)
            self.assertEqual(client.attempts, 1)
            self.assertEqual(transport.call_count, 2)

    def test_no_personal_email_or_newline_in_query(self):
        transport = Mock()
        client = FreeTavily(KEY, limit=1, transport=transport)
        for query in ("", "foo@example.invalid", "fixture\nsecond", "x" * 351):
            with self.assertRaises(SearchBlocked):
                client.search(query)
        transport.assert_not_called()

    def test_empty_search_stays_unknown(self):
        client = FreeTavily(KEY, limit=1, transport=Mock(side_effect=[quota(), response()]))
        got = client.search("Fixture")
        self.assertEqual(got["urls"], ())
        self.assertEqual(got["website_status"], "UNKNOWN")

    def test_ci_never_invokes_live_canary(self):
        with patch.dict("os.environ", {"CI": "true"}), patch("tavily_free_search.FreeTavily") as client, patch("builtins.print"):
            self.assertEqual(main(["--public-canary", "--confirm-free-research-only"]), 2)
            client.assert_not_called()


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
