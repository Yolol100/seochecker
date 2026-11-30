# Free search follow-up — release candidate, not active

Scope: SEO/controller read-only research after an owner-requested verified Leadscanner batch. No changes to the Leadscanner discovery, owner command, approved count, registries, workflows or schemas. No new prospect provider calls in CI or production. No automatic outreach, claim, price, contract, purchase or sales conclusion.

## Provider and budget

Official references (checked 2026-11-30): https://www.tavily.com/pricing ; https://help.tavily.com/articles/8298987937-billing-credits-usage-limits ; https://help.tavily.com/articles/5880393096-permitted-use-customer-applications ; https://www.tavily.com/acceptable-use-policy ; https://docs.tavily.com/documentation/api-reference/endpoint/usage ; https://docs.tavily.com/documentation/api-reference/endpoint/search .

Researcher is free with 1,000 credits per month, one credit per basic search. Commercial research is permitted subject to the AUP; use to facilitate unsolicited commercial communications is prohibited. No live prospect search before authorized use-case and privacy/retention review, source release, and explicit separate activation. Do not interpret a general commercial-use statement as permission for unsolicited acquisition.

Account owner: create/accept terms yourself, keep PAYG off, no payment method, set a dedicated API key cap <= 1000, protect the key outside repositories/logs/chat. The documented usage response must actually confirm free plan, zero PAYG usage and allocation, and finite key cap. Unknown fields or values block. The client uses one fixed HTTPS host, basic search, explicit no auto-parameters, bounded response, one credit expected, checks actual remaining account/key quota before every search, reserves each attempt and never retries automatically. This is not an independent billing guarantee; a dedicated account with PAYG disabled remains necessary.

After that preflight and owner authorization, a local fixed public benchmark may be run with TAVILY_API_KEY provided securely through the environment:

    python scripts/tavily_free_search.py --public-canary --confirm-free-research-only

This prints only aggregate counts. No production credentials in CI. No prospect CLI. Results are candidate URLs, not validated profile existence, ownership, site absence, campaign activity or new leads.

## Existing audit review (read-only)

With the exact reviewed Leadscanner scripts on PYTHONPATH and the existing read-only Sheets credential configured securely:

    python scripts/private_audit_review.py --run-id <original run> --goal <verified goal>

Reuses the verified batch and exact run/key/source hash/checker/freshness binding in OpportunityAudits. Returns only anonymous counts of technical review actions. HTTP errors, truncated HTML and stale or incomplete evidence cannot produce a recommendation. Metadata and canonical issues generate a technical review, not a proven need for a new website. Absence of structured data or presence of a Meta Pixel alone does not trigger a recommendation. No persistent data, extra website requests, provider calls, sales ranking or commercial offer.

## Three-stage production acceptance (still blocked)

1. Website search: reuse existing NoWebsiteHints, complete current suppression before any additional searches, use only permitted public organization identifiers, max 25 hints, two searches each. Independently validate identity and official website; provider results alone remain hints. Missing result never confirms no website. Recheck discovered domains against suppressions. Preserve original unverified status.
2. Profiles: use the verified cohort; separately check current Google and OpenAI eligibility. A search-provider result is not verified profile/claim evidence. Require authorized primary source and exact branch/domain match. No Maps scraping or Business Hub extraction. Unknown or unavailable stays UNKNOWN/NOT_RUN. Do not send verification codes or claim anything. Plan maximum one search per eligible platform per business in the first bounded run; stop at credit limit, report unprocessed scope. Current official OpenAI help: https://help.openai.com/en/articles/20001635-setting-up-your-business-on-chatgpt .
3. Controller chooses a proposed smallest relevant service from verified specialist facts; owner retains final commercial decision. Use existing private evidence schema only after compatibility, atomic/idempotent readback and explicit authorization are proven. Do not add commercial fields to Leads, new registers or automated contact. Existing private_audit_review provides automatic technical review actions; it does not select final sales services.

Before wiring an owner-only reusable workflow: verify provider account/credentials, permission, fresh source manifests, exact pins, bounded successful public canary, a separately authorized 1–5 company read-only trial, actual primary-source evidence, independent QA, privacy and source-policy release, compatible private storage/readback, regressions and rollback. Do not activate from a boolean or a green CI alone. No schedules or paid fallback. If unresolved, retain previous production flow; this candidate is not a production release.
