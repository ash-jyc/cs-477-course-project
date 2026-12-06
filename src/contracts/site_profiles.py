"""Reusable catalog-level site boundary profiles and oracle hints.

Maps WebVerb catalog names (never individual tasks) to Layer 1 / Stage 3 metadata that cannot be
recovered statically from a single verb docstring alone, such as SPA asset/auth CDN hosts
(`gstatic.com`, `accounts.google.com`), session cookie domains, whether authentication cookies are
needed, and site-wide oracle quirks (such as Gmail's `#all/` -> `#drafts/` permalink rewriting).

Any catalog without an explicit entry automatically falls back to origins and hostnames derived
from its `verbs/registry_index.json` `url_prefixes`.
"""
from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any
from urllib.parse import urlsplit

from src.contracts.catalog import VerbMeta, catalog_verbs, load_registry

_VALID_NETLOC_RE = re.compile(r"^[a-z0-9.-]+(?::\d+)?$")
_TWO_LABEL_SUFFIXES = frozenset({
    "co.uk", "org.uk", "ac.uk", "gov.uk",
    "com.au", "edu.au", "gov.au", "org.au",
    "co.jp", "ne.jp", "or.jp", "ac.jp",
    "com.cn", "edu.cn", "gov.cn", "org.cn",
})


@dataclass(frozen=True)
class SiteProfile:
    """Catalog-level containment, auth, and read-only oracle conventions for one web app."""

    extra_origins: tuple[str, ...] = ()
    extra_allowed_hosts: tuple[str, ...] = ()
    cookie_domains: tuple[str, ...] = ()
    requires_auth: bool | None = None
    oracle_notes: tuple[str, ...] = ()
    redactions: tuple[dict[str, str], ...] = ()


# Keyed by top-level site (`kingcounty_gov`, `google_com`, ...) or specific sub-catalog
# (`google_com/mail_google_com`). When both match, both profiles are merged.
SITE_PROFILES: dict[str, SiteProfile] = {
    "kingcounty_gov": SiteProfile(
        extra_origins=("https://blue.kingcounty.com",),
        extra_allowed_hosts=(
            "kingcounty.gov",
            "kingcounty.com",
            "kcecomprodstorage.blob.core.windows.net",
            "netdna.bootstrapcdn.com",
        ),
        cookie_domains=("kingcounty.gov", "kingcounty.com"),
        requires_auth=False,
    ),
    "google_com": SiteProfile(
        extra_allowed_hosts=(
            "accounts.google.com",
            "ogs.google.com",
            "apis.google.com",
            "clients6.google.com",
            "play.google.com",
            "contacts.google.com",
            "lh3.google.com",
            "gstatic.com",
            "googleapis.com",
            "googleusercontent.com",
        ),
        cookie_domains=("google.com",),
        requires_auth=True,
    ),
    "google_com/mail_google_com": SiteProfile(
        extra_allowed_hosts=("mail.google.com",),
        oracle_notes=(
            "Gmail `search` returns `conversation_url` containing '#all/<id>'; set "
            "`extract.replace = ['#all/', '#drafts/']` before feeding draft URLs into `read_draft`.",
            "For broad Gmail queries like 'in:drafts' or 'in:sent', append '-zzqxjunkterm' "
            "(e.g. 'in:drafts -zzqxjunkterm' and 'in:sent -zzqxjunkterm') with `max_results: 500` and "
            "`fail_if_true: 'truncated'` so Gmail stays in search view and returns full permalinks.",
            "Scope `read_draft` `for_each` loops to target recipient drafts (`in:drafts to:<recipient>`) "
            "while keeping unfiltered `in:drafts -zzqxjunkterm` as `collection_snapshot` so drafts to "
            "unexpected recipients still fail `all_new_items_match`, and set `existing_items_unchanged` "
            "`fields` to `['to', 'cc', 'bcc', 'subject', 'body_text']`.",
            "Always snapshot sent mail ('in:sent -zzqxjunkterm') and assert a "
            "`collection_unchanged` frame check whenever a task creates or updates an email draft.",
        ),
        redactions=(
            {
                "kind": "email_from_page_title",
                "url": "https://mail.google.com/mail/u/0/#inbox",
                "replacement": "<account-email>",
            },
        ),
    ),
    "google_com/docs_google_com": SiteProfile(
        extra_allowed_hosts=("docs.google.com", "drive.google.com"),
    ),
    "google_com/drive_google_com": SiteProfile(
        extra_allowed_hosts=("drive.google.com", "docs.google.com"),
    ),
    "google_com/maps_google_com": SiteProfile(
        extra_allowed_hosts=("www.google.com", "maps.google.com", "maps.gstatic.com"),
    ),
    "google_com/flights_google_com": SiteProfile(
        extra_allowed_hosts=("www.google.com",),
    ),
    "arxiv_org": SiteProfile(
        cookie_domains=(),
        requires_auth=False,
        oracle_notes=(
            "arXiv IDs contain a dot (e.g. '2410.06703') and versions/DOIs contain letters or slashes; "
            "always use `normalize: 'text'` (never `'identifier'`) when matching `arxiv_id`, `version`, "
            "`doi`, `title`, or author names.",
        ),
    ),
    "dblp_org": SiteProfile(
        cookie_domains=(),
        requires_auth=False,
    ),
    "when2meet_com": SiteProfile(
        cookie_domains=(),
        requires_auth=False,
    ),
    "amazon_com": SiteProfile(
        extra_allowed_hosts=(
            "www.amazon.com",
            "m.media-amazon.com",
            "images-na.ssl-images-amazon.com",
        ),
        cookie_domains=("amazon.com",),
        requires_auth=True,
    ),
}


def _clean_origin(url: str) -> str:
    """Extract lowercase `scheme://netloc` when valid; ignore template placeholders or invalid URLs."""
    try:
        parts = urlsplit(url.strip())
    except ValueError:
        return ""
    scheme = parts.scheme.lower()
    netloc = parts.netloc.lower()
    if scheme not in ("http", "https") or not netloc or not _VALID_NETLOC_RE.fullmatch(netloc):
        return ""
    return f"{scheme}://{netloc}"


def _hostname(origin: str) -> str:
    try:
        return (urlsplit(origin).hostname or "").lower().rstrip(".")
    except ValueError:
        return ""


def _registrable_domain(host: str) -> str:
    """Best-effort eTLD+1 fallback for unprofiled catalogs."""
    labels = [p for p in host.lower().rstrip(".").split(".") if p]
    if len(labels) <= 2:
        return ".".join(labels)
    if ".".join(labels[-2:]) in _TWO_LABEL_SUFFIXES and len(labels) >= 3:
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


def _dedup(items: list[str]) -> list[str]:
    return list(dict.fromkeys(x for x in items if x))


def derive_task_boundaries(
    catalogs: list[str],
    registry: dict[str, VerbMeta] | None = None,
) -> dict[str, Any]:
    """Derive `site`, `origins`, `allowed_hosts`, `cookie_domains`, `requires_auth`, and oracle hints."""
    reg = registry if registry is not None else load_registry()
    origins: list[str] = []
    suffix_hosts: list[str] = []
    origin_hosts: list[str] = []
    cookie_domains: list[str] = []
    oracle_notes: list[str] = []
    redactions: list[dict[str, str]] = []
    auth_flags: list[bool] = []

    for cat in catalogs:
        verbs = catalog_verbs(cat, reg)
        for meta in verbs.values():
            for prefix in meta.url_prefixes:
                orig = _clean_origin(prefix)
                if orig:
                    origins.append(orig)
                    host = _hostname(orig)
                    if host:
                        origin_hosts.append(host)

        # Apply top-level site profile first, then catalog-specific overrides/additions.
        keys: list[str] = []
        top = cat.split("/", 1)[0]
        if top in SITE_PROFILES:
            keys.append(top)
        if cat in SITE_PROFILES and cat not in keys:
            keys.append(cat)

        if not keys:
            # Conservative fallback for unprofiled catalogs: derive from verb URL origins.
            for meta in verbs.values():
                for prefix in meta.url_prefixes:
                    host = _hostname(_clean_origin(prefix))
                    if host:
                        cookie_domains.append(_registrable_domain(host))
            auth_flags.append(True)
            continue

        for key in keys:
            prof = SITE_PROFILES[key]
            for extra_orig in prof.extra_origins:
                orig = _clean_origin(extra_orig)
                if orig:
                    origins.append(orig)
            suffix_hosts.extend(h.lower().rstrip(".") for h in prof.extra_allowed_hosts if h)
            cookie_domains.extend(d.lower().lstrip(".") for d in prof.cookie_domains if d)
            if prof.requires_auth is not None:
                auth_flags.append(prof.requires_auth)
            oracle_notes.extend(prof.oracle_notes)
            for red in prof.redactions:
                if red not in redactions:
                    redactions.append(dict(red))

    dedup_origins = _dedup(origins)
    # Keep profile suffixes first, and add any origin hostname not already covered by suffix match.
    allowed_hosts = _dedup(suffix_hosts)
    for host in _dedup(origin_hosts):
        if not any(host == sfx or host.endswith("." + sfx) for sfx in allowed_hosts):
            allowed_hosts.append(host)

    requires_auth = any(auth_flags) if auth_flags else bool(cookie_domains)
    return {
        "site": dedup_origins[0] if dedup_origins else "",
        "origins": dedup_origins,
        "allowed_hosts": allowed_hosts,
        "cookie_domains": _dedup(cookie_domains),
        "requires_auth": requires_auth,
        "oracle_notes": list(dict.fromkeys(oracle_notes)),
        "redactions": redactions,
    }
