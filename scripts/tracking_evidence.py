"""Static advertising-tag hints from already fetched HTML; never executes or loads tags."""
import re
from html.parser import HTMLParser
from urllib.parse import parse_qs, urlsplit

# Tokenize literals and comments separately, rather than searching arbitrary page text.
_JS = re.compile(r"""//[^\r\n]*|/\*[\s\S]*?(?:\*/|$)|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`|[A-Za-z_$][\w$]*|\d+|[^\s]""")
_AW = re.compile(r"AW-[0-9]+")
_AW_CONVERSION = re.compile(r"AW-[0-9]+/[A-Za-z0-9_-]+")
_META_EVENTS = frozenset({"Lead", "Purchase", "CompleteRegistration", "Contact",
                          "Schedule", "SubmitApplication", "InitiateCheckout", "AddToCart"})


def _literal(token):
    return token[1:-1] if len(token) >= 2 and token[0] in "'\"" and token[-1] == token[0] else None


def _script_signals(source, found):
    tokens = [m.group() for m in _JS.finditer(source)
              if not m.group().startswith(("//", "/*"))]
    for i in range(len(tokens) - 4):
        name, paren, action, comma, target = tokens[i:i+5]
        if paren != "(" or comma != "," or name not in {"gtag", "fbq"}:
            continue
        action, target = _literal(action), _literal(target)
        if not target:
            continue
        if name == "gtag" and action == "config" and _AW.fullmatch(target):
            found.add("google_ads_destination")
        elif name == "gtag" and action == "event" and target == "conversion":
            # Accept the standard literal send_to property inside the same call.
            if tokens[i+5:i+7] != [",", "{"]:
                continue
            depth = 0
            # Bound work even on malformed, adversarial inline scripts.
            for j in range(i+6, min(len(tokens), i+262)):
                token = tokens[j]
                if token == "{":
                    depth += 1
                elif token == "}":
                    depth -= 1
                    if depth == 0:
                        break
                elif depth == 1 and token in {"send_to", "'send_to'", '"send_to"'}:
                    if tokens[j+1:j+2] == [":"] and j+2 < len(tokens):
                        value = _literal(tokens[j+2])
                        if value and _AW_CONVERSION.fullmatch(value):
                            found.update(("google_ads_destination", "google_ads_conversion"))
        elif name == "fbq" and action == "init" and target.isascii() and target.isdecimal():
            found.add("meta_pixel_configuration")
        elif name == "fbq" and action == "track" and target in _META_EVENTS:
            found.add("meta_conversion_event")


def _resource_signals(value, found):
    if not value:
        return
    try:
        p = urlsplit(value if not value.startswith("//") else "https:" + value)
        if p.scheme not in {"http", "https"} or p.username or p.password:
            return
        host = p.hostname
        q = parse_qs(p.query, max_num_fields=128)
    except ValueError:
        return
    if host in {"www.googletagmanager.com", "googletagmanager.com"} and p.path == "/gtag/js":
        if any(_AW.fullmatch(v) for v in q.get("id", [])):
            found.add("google_ads_destination")
    if host in {"www.googleadservices.com", "googleadservices.com",
                "googleads.g.doubleclick.net"}:
        if re.fullmatch(r"/pagead/conversion/[0-9]+/?", p.path) and any(q.get("label", [])):
            found.update(("google_ads_destination", "google_ads_conversion"))
        elif re.fullmatch(r"/pagead/viewthroughconversion/[0-9]+/?", p.path):
            found.update(("google_ads_destination", "google_ads_remarketing_endpoint"))
    if host == "connect.facebook.net" and p.path.endswith("/fbevents.js"):
        found.add("meta_pixel_library")
    if host in {"www.facebook.com", "facebook.com"} and p.path.rstrip("/") == "/tr":
        if any(v.isascii() and v.isdecimal() for v in q.get("id", [])):
            found.add("meta_pixel_configuration")
            if any(v in _META_EVENTS for v in q.get("ev", [])):
                found.add("meta_conversion_event")


class _TagParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.found = set()
        self.script = False
        self.template_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag == "template":
            self.template_depth += 1
        if self.template_depth:
            return
        attrs = dict(attrs)
        if tag == "script":
            kind = (attrs.get("type") or "").strip().lower()
            self.script = kind in {"", "text/javascript", "application/javascript", "module"} and not attrs.get("src")
            if kind in {"", "text/javascript", "application/javascript", "module"}:
                _resource_signals(attrs.get("src"), self.found)
        elif tag == "img":
            _resource_signals(attrs.get("src"), self.found)

    def handle_endtag(self, tag):
        if tag == "template":
            self.template_depth = max(0, self.template_depth - 1)
        elif tag == "script":
            self.script = False

    def handle_data(self, data):
        if self.script and not self.template_depth:
            _script_signals(data, self.found)


def inspect_tracking_html(html, *, truncated=False):
    parser = _TagParser()
    parser.feed(html)
    parser.close()
    return {
        "scope": "static_html_prefix" if truncated else "static_html",
        "status": "OBSERVED" if parser.found else "UNKNOWN" if truncated else "NOT_OBSERVED",
        "signals": sorted(parser.found),
        "campaign_activity": "NOT_RUN",
        "tag_execution": "NOT_RUN",
        "consent_compliance": "NOT_RUN",
        "landing_page_quality": "NOT_RUN",
    }
