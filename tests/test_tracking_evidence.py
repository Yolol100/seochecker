import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from seo_basic_check import analyze_html
from tracking_evidence import inspect_tracking_html
from lead_batch_technical import inspect_site


class TrackingEvidenceTests(unittest.TestCase):
    def test_google_destination_conversion_and_remarketing(self):
        html = """<script src="https://www.googletagmanager.com/gtag/js?id=AW-12345"></script>
        <script>gtag('config', 'AW-12345'); gtag('event', 'conversion',
        {'send_to':'AW-12345/synthetic_label'});</script>
        <img src="https://googleads.g.doubleclick.net/pagead/viewthroughconversion/12345/">"""
        got = inspect_tracking_html(html)
        self.assertEqual(got["signals"], ["google_ads_conversion", "google_ads_destination",
                                          "google_ads_remarketing_endpoint"])
        self.assertEqual(got["campaign_activity"], "NOT_RUN")
        self.assertEqual(got["landing_page_quality"], "NOT_RUN")
        self.assertNotIn("12345", str(got))

    def test_meta_pixel_and_events_are_static_only(self):
        html = """<script>fbq('init','123456'); fbq('track','Lead');</script>
        <script src="https://connect.facebook.net/en_US/fbevents.js"></script>
        <noscript><img src="https://www.facebook.com/tr?id=123456&amp;ev=Purchase"></noscript>"""
        got = inspect_tracking_html(html)
        self.assertEqual(got["signals"], ["meta_conversion_event", "meta_pixel_configuration",
                                          "meta_pixel_library"])
        self.assertEqual(got["tag_execution"], "NOT_RUN")
        self.assertNotIn("123456", str(got))

    def test_analytics_comments_templates_json_and_spoofed_hosts_are_not_ads(self):
        html = """<!-- <script>gtag('config','AW-1')</script> -->
        <pre>fbq('init','123')</pre><script type="application/json">{"x":"AW-123"}</script>
        <template><img src="https://www.facebook.com/tr?id=123"></template>
        <script type="text/plain">gtag('config','AW-123')</script>
        <script>// gtag('config','AW-123');
        /* fbq('init','123'); */ const example = "gtag('config','AW-123')";
        gtag('config','G-ABCD');</script>
        <script src="https://www.googletagmanager.com/gtm.js?id=GTM-ABCD"></script>
        <script src="https://www.googletagmanager.com.invalid/gtag/js?id=AW-123"></script>
        <img src="https://www.facebook.com.invalid/tr?id=123">"""
        self.assertEqual(inspect_tracking_html(html)["status"], "NOT_OBSERVED")

    def test_google_conversion_requires_explicit_ads_destination(self):
        html = """<script>gtag('event','conversion', {'send_to':'G-ABCD'});
        gtag('event','purchase',{'send_to':'AW-123/label'});</script>"""
        self.assertEqual(inspect_tracking_html(html)["signals"], [])

    def test_truncated_negative_is_unknown_and_positive_is_observed(self):
        self.assertEqual(inspect_tracking_html("", truncated=True)["status"], "UNKNOWN")
        self.assertEqual(inspect_tracking_html(
            "<script>gtag('config','AW-123');</script>", truncated=True)["status"], "OBSERVED")

    def test_unclosed_conversion_calls_have_bounded_inspection(self):
        html = "<script>" + "gtag('event','conversion',{" * 4000 + "</script>"
        self.assertEqual(inspect_tracking_html(html)["signals"], [])

    def test_cookiebot_marked_advertising_code_and_image(self):
        html = """<script type="text/plain" data-cookieconsent="statistics, marketing">
        gtag('config','AW-123');</script>
        <script type="text/plain" data-cookieconsent="marketing"
        src="https://connect.facebook.net/en_US/fbevents.js"></script>
        <img data-cookieconsent="marketing"
        data-cookieblock-src="https://www.facebook.com/tr?id=123&amp;ev=Lead">"""
        got = inspect_tracking_html(html)
        self.assertEqual(got["status"], "OBSERVED")
        self.assertEqual(got["signals"], ["google_ads_destination", "meta_conversion_event",
                                         "meta_pixel_configuration", "meta_pixel_library"])
        self.assertEqual(got["signals"], got["consent_marked_signals"])
        self.assertEqual(got["unmarked_signals"], [])
        self.assertEqual(got["tag_execution"], "NOT_RUN")
        self.assertEqual(got["consent_compliance"], "NOT_RUN")
        self.assertEqual(got["campaign_activity"], "NOT_RUN")
        self.assertNotIn("123", str(got))

    def test_complianz_marked_script_and_ordinary_tag_remain_distinct(self):
        html = """<script type="text/plain" data-category="marketing" data-service="facebook">
        fbq('init','123');</script>
        <script>gtag('config','AW-123');</script>"""
        got = inspect_tracking_html(html)
        self.assertEqual(got["consent_marked_signals"], ["meta_pixel_configuration"])
        self.assertEqual(got["unmarked_signals"], ["google_ads_destination"])
        self.assertEqual(got["signals"], ["google_ads_destination", "meta_pixel_configuration"])

    def test_markers_without_ad_code_and_unsupported_markup_still_negative(self):
        html = """<script type="text/plain" data-cookieconsent="marketing">gtag('config','G-ABC');</script>
        <script type="text/plain" data-cookieconsent="ignore,marketing">gtag('config','AW-123');</script>
        <script type="application/json" data-cookieconsent="marketing">"AW-123"</script>
        <script type="text/plain" data-category="functional">fbq('init','123');</script>
        <script type="text/plain" data-cookieconsent="marketing"
        src="https://www.googletagmanager.com.invalid/gtag/js?id=AW-123"></script>
        <img data-cookieblock-src="https://www.facebook.com/tr?id=123">
        <template><script type="text/plain" data-category="marketing">gtag('config','AW-123');</script></template>"""
        got = inspect_tracking_html(html, truncated=True)
        self.assertEqual(got["status"], "UNKNOWN")
        self.assertEqual(got["signals"], [])
        self.assertEqual(got["consent_marked_signals"], [])

    def test_marked_signal_and_unmarked_duplicate_are_not_erased(self):
        html = """<script type="text/plain" data-category="marketing">gtag('config','AW-123');</script>
        <script>gtag('config','AW-123');</script>"""
        got = inspect_tracking_html(html, truncated=True)
        self.assertEqual(got["status"], "OBSERVED")
        self.assertEqual(got["signals"], ["google_ads_destination"])
        self.assertEqual(got["unmarked_signals"], got["consent_marked_signals"])

    def test_core_and_private_batch_reuse_html_without_tag_requests(self):
        html = """<script type="text/plain" data-cookieconsent="marketing">gtag('config','AW-123');</script>"""
        result = analyze_html(html, "https://example.invalid/")
        self.assertEqual(result["advertising_tag_evidence"]["signals"], ["google_ads_destination"])
        calls = []
        def fetch(url, **kwargs):
            calls.append(url)
            return SimpleNamespace(status=404 if url.endswith("robots.txt") else 200,
                body="" if url.endswith("robots.txt") else html, url=url,
                headers={"Content-Type": "text/html"}, truncated=False)
        status, facts = inspect_site("https://example.invalid/", fetch=fetch)
        self.assertEqual(status, "BEVESTIGD")
        self.assertEqual(facts["advertising_tag_evidence"]["signals"], ["google_ads_destination"])
        self.assertEqual(facts["advertising_tag_evidence"]["consent_marked_signals"], ["google_ads_destination"])
        self.assertEqual(facts["sales_opportunity"], "NIET_BEWEZEN")
        self.assertEqual(calls, ["https://example.invalid/robots.txt", "https://example.invalid/"])
