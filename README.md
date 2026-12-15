# SEO Checker — Technical SEO Evidence

> **Supporting engineering project · technical SEO · bounded crawling · regression evidence**

**Developer profile:** [Andrew Baeten](https://github.com/Yolol100) · [GitHub project index](https://github.com/Yolol100?tab=repositories)

SEO Checker turns public website targets into repeatable technical SEO evidence. Project SEO owns strategy and interpretation; this repository owns controlled technical observation, scope metadata and regression evidence. Ahrefs and GSC remain separate evidence sources.

## Quick portfolio review

**Problem:** Technical SEO findings are hard to compare when crawl scope, rendering and audit versions change between checks.

**Approach:** This toolkit performs bounded public-URL checks and keeps crawlability, HTML validation, rendered observations and before/after comparisons as distinct evidence layers.

**Inspect the work:** [Safe HTTP implementation](scripts/safe_http.py) · [Test suite](tests/) · [GitHub Actions workflows](.github/workflows/) · [Post-publication checks](scripts/verify_page_expectations.py).

**Evidence boundary:** These checks support technical diagnosis; they do not establish higher rankings, traffic gains or a fully audited production website.

## Evidence chain

`Ahrefs/GSC/SEO-selected scope -> SEO Checker -> normalized findings/relations -> fix -> compatible baseline comparison -> evidence manifest`

The default branch never stores client truth, GSC/Ahrefs exports, target inventories or run evidence.

## Static advertising-tag evidence

The safe HTML core and private owner lead-batch report expose `advertising_tag_evidence`: fixed labels for visible Google Ads destinations/conversion or remarketing endpoints, and Meta Pixel configuration/library/conversion events. The same bounded HTML is reused; no added requests, API keys, raw IDs or executed tags. Plain GA/GTM, comments and unrelated hosts are not advertising evidence. `NOT_OBSERVED` only describes inspected markup; a truncated negative is `UNKNOWN`. Campaign activity, tag execution, consent compliance and landing-page quality remain `NOT_RUN`. Explicit disabled Cookiebot (`data-cookieconsent`, `data-cookieblock-src`) and Complianz (`data-category`, `type=text/plain`) markup is inspected separately: `signals` is the union of `consent_marked_signals` and `unmarked_signals`. This records markup only, not consent behavior or tag execution. Unmarked plain-text scripts, unsupported markers, comments, templates and ordinary analytics remain excluded. Dynamic containers, server-side tags and other consent-gated markup may not be visible. Markup references: [Cookiebot manual blocking](https://support.cookiebot.com/hc/en-us/articles/4405978132242-Manual-cookie-blocking), [Complianz developer guide](https://complianz.io/help/wordpress/configuration/developers-guide-for-third-party-integrations/). Sources: [Google tag destinations](https://developers.google.com/tag-platform/gtagjs/configure), [conversion events](https://developers.google.com/tag-platform/devguides/conversions), [Meta Pixel](https://www.facebook.com/business/tools/meta-pixel).

## Private preparation candidate

See [compact preparation contract](docs/free-search-followup.md). The existing private audit includes review actions and first-party map hints. No external search provider, extra crawl, claim or commercial score. Private audit storage uses the existing bounded schema only; duplicate keys, changed replays, malformed readback and insufficient capacity fail closed. No existing audit is rewritten. Private lead SEO follows the same final robots host comparison as UX for the exact www/non-www alias, applying the fetched rules to the original target ([RFC 9309 §2.3.1.2](https://www.rfc-editor.org/rfc/rfc9309.html#section-2.3.1.2)); unrelated final hosts, credentials, nonstandard ports and query-bearing targets remain blocked. No stored URL or prior audit is changed.

The optional historical lead audit is invoked by the same authorized Leadscanner workflow against its exact previously verified cohort of 100, 200 or 300. The SEO-owned workflow observes only missing technical evidence; Designchecker separately observes missing UX evidence after the SEO job. Both use the existing append-only private writer, fresh suppression checks and exact readback, with no new discovery or client data in GitHub.

## Two safety levels

**Safe bounded core** works on a maximum of 500 explicit public URLs. Repository-owned HTTP follows every redirect through `scripts/safe_http.py`: all DNS answers must be globally routable and each TCP connection is pinned to a validated IP while Host/SNI keeps the original hostname.


The safe core also records a **Googlebot Search fetch-prefix** observation for HTML/text responses. Current Google Search Central documentation (checked 2026-09-18) says Googlebot crawls the first 2 MB of supported non-PDF file types and the first 64 MB of PDFs, with the file-size limit applied to uncompressed data. The checker requests identity encoding and bounds the HTML body at 2,000,000 bytes; it reports whether more response-body bytes exist beyond that point. This is a conservative response-body observation: HTTP header bytes are not counted by the checker, so it is not represented as a byte-for-byte emulation of Google's crawler.

The safe core also evaluates `robots.txt` as a separate Googlebot **crawlability** evidence layer. It supports Googlebot-specific versus wildcard groups, `Allow`/`Disallow`, longest-match specificity, `*` wildcards and terminal `$` anchors. A robots block is never rewritten into a `noindex` claim: crawl permission and indexability remain separate evidence classes. Current Google fetch semantics are explicit: `2xx` responses are parsed, `4xx` responses except `429` mean no crawl restrictions, while `429`, `5xx` and network/fetch failures remain temporarily unknown because Google may rely on previously cached robots state. The resulting state is carried into `reports/technical-findings.json`, relationship checks in `reports/technical-graph.json`, and before/after regression classification.

The existing `reports/basic-seo.json` and `reports/url-batch.json` also expose `robots_ai_policy`: observations of OAI-SearchBot, GPTBot, Claude-SearchBot, ClaudeBot, Claude-User, Google-Extended and an explicitly declared shared `__usage_ai-training` preference. No additional HTTP fetch is made; the same cached rules and parser are reused. Incomplete, non-200, non-plain-text or cross-origin robots responses remain unknown for this observation. Rules and explicit groups are not proof of actual bot access, training use, AI citations or visibility. Google-Extended is a usage control, not a separate crawler or a Google Search ranking signal. The shared preference is separate from provider-specific decisions; ChatGPT-User is excluded because robots rules may not apply. Google Search AI controls in Search Console remain separate. Sources (checked 2026-12-13): [OpenAI crawlers](https://developers.openai.com/api/docs/bots), [Anthropic crawler controls](https://support.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler), [Google-Extended](https://developers.google.com/crawling/docs/google-extended), [Google generative AI controls](https://developers.google.com/search/docs/fundamentals/gen-ai-controls). These observations do not change Googlebot/indexability findings or baseline comparison schemas.

**Trusted advanced audit** is enabled only with `trusted_render_target=true`. It may add SiteOne, SiteOne browser rendering and Lighthouse. Before SiteOne runs, `scripts/siteone_resolve.py` verifies that every requested origin resolves only to public addresses and records the result in `reports/siteone-network-preflight.json`. SiteOne then uses its native DNS/TLS stack: its 2.5.1 `--resolve` implementation is deliberately not used for HTTPS because it substitutes the URL hostname with the raw IP and can break TLS/SNI on otherwise healthy sites. Browser/crawler evidence therefore remains restricted to explicitly trusted targets.

## Crawl scopes

`bounded` is the default. It verifies exactly the supplied runtime URL set. SiteOne, when enabled for a trusted target, uses `--url-list` plus `--single-page` and cannot silently expand the page scope.

`sitewide` requires a trusted target. SiteOne discovers pages with an explicit `sitewide_max_urls` cap. Plain and rendered discoveries are unioned before the detailed HTTP parser runs. Error-status pages remain in the effective set. A site-wide completeness claim is valid only when `reports/crawl-scope.json` says `scope_complete: true`.

## Rendered DOM

Set `render_js=true` only when JavaScript can change SEO-relevant output. `reports/rendered-technical-findings.json` is a separate `rendered_dom` layer. Missing requested rendered URLs fail closed. SiteOne JSON does not reliably expose every rendered head relation; decision-critical non-exported signals still require dedicated browser/DOM evidence.

## Regression comparison

A later run can set `baseline_run_id=<earlier successful SEO Audit run>`. The workflow verifies repository, workflow, target, runtime scope, baseline run ID/status/commit, SHA-256 hashes for `technical-findings.json` and `technical-graph.json`, and the supported evidence schemas before comparison. The currently supported comparison set is evidence-manifest schema 1.2 plus technical-findings and technical-graph schema 1.3. Older or unknown schemas fail closed until an explicit migration exists. Only after all compatibility checks pass is `reports/regression-diff.json` generated. URL regressions — including newly blocked Googlebot crawlability — and new warning/error relationship issues can fail the run; informational graph observations do not automatically count as regressions.

## Sitemap and markup safety

Sitemap fetches use the pinned HTTP layer, compressed/raw and decompressed byte limits, URL/sitemap count caps, and reject DTD/ENTITY declarations. No advertised sitemap candidates is reported as `not_applicable`; applicable extraction is `complete` only when it finishes without errors or truncation. Sitemap extraction problems are evidence about the target; they do not masquerade as checker execution failures.

Nu HTML Checker never fetches the target directly. `scripts/fetch_html_snapshot.py` first creates a safely fetched local HTML snapshot; Nu validates that local file. The workflow resolves the current official `validator/validator` `latest` release at run time, requires exactly one `vnu.jar`, verifies the downloaded bytes against the SHA-256 digest published in GitHub release metadata, and stores the exact release ID, asset ID, source commit and digest in `reports/vnu-tool-metadata.json`. This avoids stale rolling-release asset IDs without weakening integrity verification.

## Reproducible runtimes

Python-using GitHub Actions jobs are explicitly pinned to Python 3.14.7 through an immutable `actions/setup-python` v7.0.0 commit. Node tooling is lockfile-installed and the existing three-run Lighthouse CLI is pinned to 13.6.0. The transitive `glob` and `minimatch` versions are pinned to security-fixed releases (14.0.6 and 11.0.10) and checked in CI; the historic `lighthouse-ci` toolkit identifier is retained for compatibility. The Nu runtime uses Java 17 through immutable `actions/setup-java` v6.0.1. Checkout and upload actions are also pinned to immutable commit SHAs. Dependabot watches npm and GitHub Actions weekly.

## Evidence manifest

`reports/evidence-manifest.json` uses schema 1.2. It records request/source provenance, run/commit identity, artifact hashes, runtime URL fingerprint and generic scope fields including `scope_complete`, `crawl_limit_reached` and `effective_url_count`. Sitewide legacy aliases remain only for backward compatibility.

Every literal `reports/*` audit artifact is toolkit-contract-owned and, except for the manifest itself, included in the manifest hashing path before upload. Redundant SiteOne text reports are deliberately disabled so uploaded report files cannot bypass provenance.

## Main artifacts

Read `reports/evidence-manifest.json` first. Relevant layers include:

- `reports/basic-seo.json`
- `reports/crawl-scope.json`
- `reports/siteone-network-preflight.json`
- `reports/technical-findings.json`
- `reports/technical-graph.json`
- `reports/rendered-technical-findings.json`
- `reports/sitemap-extraction.json`
- `reports/lighthouse-summary.json`
- `reports/target-snapshot.json`
- `reports/vnu-tool-metadata.json`
- `reports/w3c-nu.json`
- `reports/baseline-validation.json`
- `reports/regression-diff.json`

## Evidence boundaries

GSC is the owned Google Search/index evidence source. Ahrefs owns its market, keyword, backlink and competitive data. SEO Checker owns reproducible technical observations. The SEO Skill and Project SEO sources own interpretation, prioritization and acceptance requirements.

A green audit does not prove ranking, traffic, conversions or future indexation. Lighthouse is lab data, not CrUX field data. A robots.txt block proves crawler access restriction for the evaluated user agent; it does not by itself prove that Google has or has not indexed a URL.

## Post-publication expectations

`scripts/verify_page_expectations.py` checks non-empty typed runtime expectations using the same pinned safe HTTP layer. URL equality preserves scheme, host including `www`, non-default port, exact path and query. Keep target-specific expectation files off `main`.

## Tests

```bash
python3 -m unittest discover -s tests -v
python3 -m py_compile scripts/*.py tests/*.py
```

## License

This repository currently has no open-source license. Reuse or distribution requires explicit permission from the rights holder.
