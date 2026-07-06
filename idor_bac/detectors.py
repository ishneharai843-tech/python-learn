"""Detect object identifiers and access-control-relevant parameters.

IDOR/BAC almost always hinges on an *object reference*: a numeric id, a UUID,
an email, an org/tenant id, a filename, etc. This module locates those
references in a URL/query/body so the engine can (a) know a request is worth
cross-user testing and (b) optionally fuzz the reference.
"""

from __future__ import annotations

import re
from urllib.parse import urlsplit, parse_qsl

# Parameter names that frequently reference an object owned by a user/tenant.
ID_PARAM_HINTS = (
    "id",
    "uid",
    "user",
    "user_id",
    "userid",
    "account",
    "account_id",
    "acct",
    "org",
    "org_id",
    "orgid",
    "tenant",
    "tenant_id",
    "company",
    "customer",
    "customer_id",
    "project",
    "project_id",
    "invoice",
    "invoice_id",
    "order",
    "order_id",
    "doc",
    "document",
    "file",
    "file_id",
    "object",
    "object_id",
    "key",
    "ref",
    "uuid",
    "guid",
    "token",
    "email",
    "username",
    "profile",
    "group",
    "team",
    "workspace",
    "session_id",
)

UUID_RE = re.compile(
    r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
    r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b"
)
LONG_INT_RE = re.compile(r"(?<![\d.])\d{2,}(?![\d.])")
EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
MONGO_ID_RE = re.compile(r"\b[0-9a-fA-F]{24}\b")


def _param_looks_like_id(name: str) -> bool:
    n = name.lower()
    return any(hint == n or n.endswith("_" + hint) or hint in n for hint in ID_PARAM_HINTS)


def find_path_ids(url: str) -> list[dict]:
    """Return object-like segments in the URL path.

    Example: ``/api/invoices/123`` -> segment ``123`` at index 3.
    """
    path = urlsplit(url).path
    segments = [s for s in path.split("/") if s != ""]
    hits: list[dict] = []
    for idx, seg in enumerate(segments):
        kind = _classify_value(seg)
        if kind:
            hits.append({"location": "path", "index": idx, "value": seg, "kind": kind})
    return hits


def find_query_ids(url: str) -> list[dict]:
    """Return query parameters that look like object references."""
    query = urlsplit(url).query
    hits: list[dict] = []
    for key, value in parse_qsl(query, keep_blank_values=True):
        kind = _classify_value(value)
        if kind or _param_looks_like_id(key):
            hits.append(
                {
                    "location": "query",
                    "name": key,
                    "value": value,
                    "kind": kind or "named-param",
                }
            )
    return hits


def find_body_ids(body: str | None) -> list[dict]:
    """Best-effort scan of a request body for object references."""
    if not body:
        return []
    hits: list[dict] = []
    for m in UUID_RE.finditer(body):
        hits.append({"location": "body", "value": m.group(0), "kind": "uuid"})
    for m in MONGO_ID_RE.finditer(body):
        hits.append({"location": "body", "value": m.group(0), "kind": "mongo-objectid"})
    for m in EMAIL_RE.finditer(body):
        hits.append({"location": "body", "value": m.group(0), "kind": "email"})
    return hits


def _classify_value(value: str) -> str | None:
    """Classify a raw value as a kind of object reference, or None."""
    if not value:
        return None
    if UUID_RE.fullmatch(value):
        return "uuid"
    if MONGO_ID_RE.fullmatch(value):
        return "mongo-objectid"
    if EMAIL_RE.fullmatch(value):
        return "email"
    if LONG_INT_RE.fullmatch(value):
        return "integer-id"
    return None


def detect(url: str, body: str | None = None) -> list[dict]:
    """Return all detected object references for a request."""
    return find_path_ids(url) + find_query_ids(url) + find_body_ids(body)


def is_testable(url: str, body: str | None = None) -> bool:
    """A request is worth cross-user testing if it references any object."""
    return len(detect(url, body)) > 0
