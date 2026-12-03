# Compact private preparation (release candidate)

SEOchecker reuses the already fetched, bounded official homepage HTML. The existing private OpportunityAudits row contains technical review actions, a first-party Google Maps link hint and local-business/online-store markup hints. No extra website visits, provider calls, records, paid APIs or commercial scores. The shared technical_review function is also used by private_audit_review for historical results. Missing or truncated evidence remains uncertain; review is not a promise of rankings, sales, or a required redesign.

## Profile and website search boundary (checked 2026-12-03)

- Google Maps link in first-party HTML is a hint, not a verified profile, owner or location. No Maps extraction or export. Google EEA terms: https://cloud.google.com/terms/maps-platform/eea
- OpenAI now allows some existing local listings outside the US to be claimed with offered phone/domain verification; adding a local listing is generally unavailable. Ecommerce/online services have separate eligibility. Check exact business, country and available method: https://help.openai.com/en/articles/20001635-setting-up-your-business-on-chatgpt
- Profile search, claim status and independent website discovery remain NOT_RUN until an authorized source can prove them. Use the controller's existing authorized public search route for unresolved items. Never claim a listing, send a verification code or infer absence from an omitted website field.
- Tavily transport removed from this candidate: its AUP prohibits facilitating unsolicited marketing communications. No approved use or runtime credentials for this workflow. https://www.tavily.com/acceptable-use-policy

## Handoff

One exact owner-requested cohort, existing private evidence rows, one shared classifier. The controller reads the existing prepared review actions and resolves only unknowns, then decides the smallest relevant service. No outreach or extra register. Code/CI acceptance is not live provider or production acceptance. Pin exact specialist revisions only in a candidate until the source, rights, private schema, real readback, bounded practice trial and rollback gates pass.
