"""No-network fixtures for free, private specialist SEO evidence."""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from lead_batch_technical import HEADERS, inspect_site, store_private_evidence


class TechnicalLeadProbeTests(unittest.TestCase):
    def test_robots_block_and_failed_source_do_not_become_sales_claims(self):
        def fetch(url, **kwargs):
            return SimpleNamespace(status=200, body="User-agent: *\nDisallow: /", url=url)
        status, details = inspect_site("https://example.invalid/", fetch=fetch, analyze=lambda *args: {})
        self.assertEqual((status, details["reason"]), ("NOT_RUN", "robots_disallowed"))
        def bad_fetch(*args, **kwargs):
            raise OSError("private host name must never go to logs")
        status, details = inspect_site("https://example.invalid/", fetch=bad_fetch, analyze=lambda *args: {})
        self.assertEqual(status, "NIET_VERIFIEERBAAR")
        self.assertNotIn("private host", str(details))

    def test_valid_html_emits_limited_technical_facts_without_paid_api(self):
        def fetch(url, **kwargs):
            if url.endswith("robots.txt"):
                return SimpleNamespace(status=404, body="", url=url)
            return SimpleNamespace(status=200, body="<html></html>", url=url,
                headers={"Content-Type":"text/html"}, truncated=False)
        def analyze(html, url):
            return {"title":"Example", "meta_descriptions":[], "h1_count":1,
                    "canonical":[url], "jsonld_types":[], "warnings":["meta description ontbreekt"],
                    "indexability_blockers":[]}
        status, facts = inspect_site("https://example.invalid/", fetch=fetch, analyze=analyze)
        self.assertEqual(status, "BEVESTIGD")
        self.assertEqual(facts["ahrefs_paid_api_units"], 0)
        self.assertEqual(facts["sales_opportunity"], "NIET_BEWEZEN")
        self.assertEqual(facts["rendered_ux"], "NOT_RUN")
        self.assertEqual(facts["review_actions"], ["SEO_METADATA_REVIEW"])
        self.assertEqual(facts["google_map_link_hint"], "UNKNOWN")
        self.assertEqual(facts["google_business_profile"], "NOT_RUN")
        self.assertEqual(facts["chatgpt_business_profile"], "NOT_RUN")

    def test_profile_hint_reuses_captured_html_without_external_fetch(self):
        from seo_basic_check import analyze_html
        from unittest.mock import Mock
        url = "https://example.invalid/"
        page = '<title>Fixture</title><a href="https://www.google.com/maps/place/fixture">Map</a>'
        fetch = Mock(side_effect=[
            SimpleNamespace(status=404, body="", url=url+"robots.txt"),
            SimpleNamespace(status=200, body=page, url=url,
                            headers={"Content-Type":"text/html"}, truncated=False)])
        status, facts = inspect_site(url, fetch=fetch)
        self.assertEqual(status, "BEVESTIGD")
        self.assertEqual(fetch.call_count, 2)
        self.assertEqual(facts["google_map_link_hint"], "OBSERVED")
        self.assertEqual(facts["google_business_profile"], "NOT_RUN")
        self.assertEqual(facts["chatgpt_business_profile"], "NOT_RUN")
        self.assertFalse(analyze_html('<a href="https://google.com.attacker.invalid/maps/place/x">X</a>', url)["google_map_link_seen"])
        self.assertFalse(analyze_html('<a href="https://google.com/search?q=x">X</a>', url)["google_map_link_seen"])
        self.assertFalse(analyze_html('<a href="https://google.com@other.invalid/maps/place/x">X</a>', url)["google_map_link_seen"])

    def test_www_alias_robots_policy_is_applied_to_original_url(self):
        for initial, alias in (
                ("https://example.invalid/", "https://www.example.invalid/"),
                ("https://www.example.invalid/", "https://example.invalid/")):
            with self.subTest(initial=initial):
                fetch = Mock(side_effect=[
                    SimpleNamespace(status=200, url=alias + "robots.txt",
                                    body="User-agent: *\nDisallow: /"),
                ])
                self.assertEqual(inspect_site(initial, fetch=fetch),
                                 ("NOT_RUN", {"reason": "robots_disallowed"}))
                self.assertEqual(fetch.call_count, 1)
                for status, body in ((404, ""), (200, "User-agent: *\nAllow: /")):
                    fetch = Mock(side_effect=[
                        SimpleNamespace(status=status, body=body, url=alias+"robots.txt"),
                        SimpleNamespace(status=200, body="<html></html>", url=alias,
                            headers={"Content-Type":"text/html"}, truncated=False),
                    ])
                    result, facts = inspect_site(initial, fetch=fetch,
                                                analyze=lambda *args: {})
                    self.assertEqual(result, "BEVESTIGD")
                    self.assertEqual(fetch.call_count, 2)
                    self.assertEqual(facts["checked_url"], alias)

    def test_robots_alias_does_not_allow_unrelated_hosts_credentials_or_ports(self):
        for final in ("https://other.invalid/robots.txt",
                      "https://example.invalid.other.invalid/robots.txt",
                      "https://shop.example.invalid/robots.txt",
                      "https://user@www.example.invalid/robots.txt",
                      "https://www.example.invalid:8443/robots.txt"):
            with self.subTest(final=final):
                fetch = Mock(return_value=SimpleNamespace(status=404, url=final, body=""))
                self.assertEqual(inspect_site("https://example.invalid/", fetch=fetch),
                                 ("NIET_VERIFIEERBAAR", {"reason":"robots_cross_origin"}))
                self.assertEqual(fetch.call_count, 1)

    def test_query_fragment_credentials_and_nonstandard_port_still_block(self):
        for url in ("https://example.invalid/?utm_source=fixture",
                    "https://example.invalid/?id=123",
                    "https://example.invalid/#fragment",
                    "https://user@example.invalid/",
                    "https://example.invalid:8443/"):
            with self.subTest(url=url):
                fetch = Mock()
                self.assertEqual(inspect_site(url, fetch=fetch),
                                 ("NIET_VERIFIEERBAAR", {"reason":"invalid_origin"}))
                fetch.assert_not_called()

    def test_www_alias_with_unavailable_robots_still_blocks(self):
        for code in (403, 429, 503):
            with self.subTest(code=code):
                fetch = Mock(return_value=SimpleNamespace(status=code,
                    url="https://www.example.invalid/robots.txt", body=""))
                self.assertEqual(inspect_site("https://example.invalid/", fetch=fetch),
                                 ("NIET_VERIFIEERBAAR", {"reason":"robots_unavailable"}))
                self.assertEqual(fetch.call_count, 1)

    def test_private_append_and_readback_no_rewrites(self):
        state={"values":[list(HEADERS)]}
        conn=Mock()
        def get(url, **kw):
            resp=Mock(status_code=200)
            if "?fields=" in url:
                resp.json.return_value={"sheets":[{"properties":{"title":"OpportunityAudits","sheetId":1,"gridProperties":{"rowCount":10000,"columnCount":len(HEADERS)}}}]}
            else:
                resp.json.return_value={"values":state["values"]}
            return resp
        def post(url, **kw):
            request=kw["json"]["requests"]
            for op in request:
                if "updateCells" in op:
                    state["values"]=[list(HEADERS)]
                if "appendCells" in op:
                    for row in op["appendCells"]["rows"]:
                        state["values"].append([cell["userEnteredValue"]["stringValue"] for cell in row["values"]])
            return Mock(status_code=200)
        conn.get.side_effect=get
        conn.post.side_effect=post
        row=["12", "Approved:abc", "hash", "seo-technical-v1", "2026-11-22T00:00:00Z", "BEVESTIGD", "{}"]
        self.assertEqual(store_private_evidence(conn,"https://sheets.googleapis.com/v4/spreadsheets/test",[row]),1)
        self.assertEqual(store_private_evidence(conn,"https://sheets.googleapis.com/v4/spreadsheets/test",[row]),0)
        self.assertEqual(state["values"],[list(HEADERS),row])

if __name__=="__main__":
    unittest.main()
