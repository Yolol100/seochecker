"""Bounded Tavily transport candidate. Search results are UNVERIFIED hints.

No live prospect caller, Sheets writes, outreach, profile claims or logging
of queries/results/credentials. Live entrypoint is one fixed public canary.
The account owner must verify Researcher/free, no payment method, no PAYG,
a dedicated capped key, source rights and permitted purpose before use.
"""
from __future__ import annotations

import argparse
import http.client
import ipaddress
import json
import os
import re
import ssl
from urllib.parse import urlsplit

HOST = "api.tavily.com"
MAX_BYTES = 512_000
MONTHLY_FREE = 1000
MAX_RUN = 250
MAX_RESULTS = 5
CANARY = "Netherlands HEMA Utrecht Steenweg official store website"


class SearchBlocked(RuntimeError):
    """Only fixed non-sensitive error codes."""


def _integer(value):
    if type(value) is not int or value < 0:
        raise SearchBlocked("usage_schema_invalid")
    return value


def free_remaining(payload):
    """Require positive proof of the free tier and no PAYG allocation."""
    try:
        account, key = payload["account"], payload["key"]
        plan = account["current_plan"]
        if not isinstance(plan, str) or plan.strip().casefold() not in {"researcher", "free"}:
            raise SearchBlocked("free_plan_not_verified")
        if _integer(account["plan_limit"]) != MONTHLY_FREE:
            raise SearchBlocked("free_plan_not_verified")
        if _integer(account["paygo_limit"]) or _integer(account["paygo_usage"]):
            raise SearchBlocked("paygo_not_disabled")
        cap = _integer(key["limit"])
        used = _integer(key["usage"])
        plan_used = _integer(account["plan_usage"])
        if not 0 < cap <= MONTHLY_FREE or used > cap or plan_used > MONTHLY_FREE:
            raise SearchBlocked("free_limit_invalid")
        return min(cap - used, MONTHLY_FREE - plan_used)
    except (KeyError, TypeError, AttributeError):
        raise SearchBlocked("usage_schema_invalid") from None


def _transport(key, method, path, payload=None):
    """TLS-verified fixed host/path, no proxy, redirect, retry or raw error body."""
    if (method, path) not in {("GET", "/usage"), ("POST", "/search")}:
        raise SearchBlocked("endpoint_not_allowed")
    conn = http.client.HTTPSConnection(HOST, timeout=15,
                                       context=ssl.create_default_context())
    try:
        conn.request(method, path, body=None if payload is None else
                     json.dumps(payload, ensure_ascii=True).encode("utf-8"),
                     headers={"Authorization": "Bearer " + key,
                              "Accept": "application/json",
                              "Content-Type": "application/json",
                              "Accept-Encoding": "identity",
                              "Connection": "close"})
        response = conn.getresponse()
        if response.status != 200:
            raise SearchBlocked("provider_http_" + str(response.status)
                                if response.status in {400,401,403,429,432,433,500,503}
                                else "provider_response_blocked")
        if ("application/json" not in (response.getheader("Content-Type") or "").lower()
                or (response.getheader("Content-Encoding") or "identity").lower() != "identity"):
            raise SearchBlocked("provider_response_type_invalid")
        data = response.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise SearchBlocked("provider_response_oversized")
        result = json.loads(data)
        if not isinstance(result, dict):
            raise SearchBlocked("provider_response_schema_invalid")
        return result
    except SearchBlocked:
        raise
    except Exception:
        raise SearchBlocked("provider_transport_unavailable") from None
    finally:
        conn.close()


def _candidate_url(value):
    """Retain only bounded HTTP(S) URL candidates; do not resolve or fetch them."""
    try:
        if (not isinstance(value, str) or not 0 < len(value) <= 2048 or
                any(c.isspace() or ord(c) < 32 for c in value) or "\\" in value):
            return None
        p = urlsplit(value)
        host = (p.hostname or "").rstrip(".")
        if (p.scheme not in {"http", "https"} or p.username is not None or
                p.password is not None or p.port not in {None, 80, 443} or
                "." not in host or host.endswith((".local", ".localhost", ".internal"))):
            return None
        try:
            ipaddress.ip_address(host)
            return None
        except ValueError:
            pass
        if not re.fullmatch(r"[a-z0-9.-]+", host.encode("idna").decode("ascii")):
            return None
        return value
    except (ValueError, UnicodeError, TypeError):
        return None


class FreeTavily:
    """One-credit searches, free budget checked before every attempt.

    This is transport, not proof of provider/purpose approval. No retry on
    timeout or quota error. Attempt is reserved before sending the request.
    """
    def __init__(self, key, *, limit, transport=None):
        if (not isinstance(key, str) or not re.fullmatch(r"tvly-[A-Za-z0-9_-]{8,250}", key)
                or type(limit) is not int or not 1 <= limit <= MAX_RUN):
            raise SearchBlocked("search_configuration_invalid")
        self._key = key
        self._transport = transport or _transport
        self.limit = limit
        self.attempts = 0
        self.credits_confirmed = 0
        self.stopped = False

    def search(self, query):
        if self.stopped or self.attempts >= self.limit:
            raise SearchBlocked("run_budget_exhausted")
        if (not isinstance(query, str) or not 1 <= len(query.strip()) <= 350 or
                any(ord(c) < 32 or ord(c) == 127 for c in query) or "@" in query):
            raise SearchBlocked("query_scope_invalid")
        try:
            if free_remaining(self._transport(self._key, "GET", "/usage")) < 1:
                raise SearchBlocked("monthly_budget_exhausted")
            self.attempts += 1
            payload = {"query": query, "search_depth": "basic",
                       "topic": "general", "max_results": MAX_RESULTS,
                       "country": "netherlands", "auto_parameters": False,
                       "include_answer": False, "include_raw_content": False,
                       "include_images": False, "include_image_descriptions": False,
                       "include_favicon": False, "include_usage": True}
            data = self._transport(self._key, "POST", "/search", payload)
            if _integer(data["usage"]["credits"]) != 1:
                raise SearchBlocked("credit_cost_unexpected")
            self.credits_confirmed += 1
            rows = data["results"]
            if not isinstance(rows, list) or len(rows) > MAX_RESULTS:
                raise SearchBlocked("search_result_schema_invalid")
            urls = []
            for row in rows:
                if not isinstance(row, dict):
                    raise SearchBlocked("search_result_schema_invalid")
                url = _candidate_url(row.get("url"))
                if url and url not in urls:
                    urls.append(url)
            # Even empty successful search is not absence/claim evidence.
            return {"status": "UNVERIFIED_HINTS", "urls": tuple(urls),
                    "website_status": "UNKNOWN", "profile_status": "UNKNOWN"}
        except SearchBlocked:
            self.stopped = True
            raise
        except Exception:
            self.stopped = True
            raise SearchBlocked("provider_result_unverifiable") from None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public-canary", action="store_true")
    parser.add_argument("--confirm-free-research-only", action="store_true")
    args = parser.parse_args(argv)
    # No prospect CLI, public CI access or default network activity.
    if (os.getenv("CI") or os.getenv("GITHUB_ACTIONS") or not args.public_canary
            or not args.confirm_free_research_only):
        print("TAVILY_CANARY=NOT_RUN")
        return 2
    try:
        client = FreeTavily(os.getenv("TAVILY_API_KEY", ""), limit=1)
        result = client.search(CANARY)
        print(json.dumps({"status": "TRANSPORT_OK",
                          "candidate_urls": len(result["urls"]),
                          "search_attempts": client.attempts,
                          "credits_confirmed": client.credits_confirmed,
                          "profile_verification": "NOT_RUN",
                          "production_go": False}))
        return 0
    except SearchBlocked as e:
        print("TAVILY_CANARY=BLOCKED " + str(e))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
