"""Load captured requests from various sources into RequestSpec objects.

Supported inputs:
  * HAR files (exported from Burp, browser devtools, mitmproxy, etc.)
  * Raw HTTP request files (the format Burp's "Copy to file" / Repeater uses)
  * Requests defined inline in the YAML config

Keeping the loaders separate from the engine means you can point the same
replay/compare logic at whatever your proxy happens to export.
"""

from __future__ import annotations

import json
from typing import Iterable
from urllib.parse import urljoin

from .models import RequestSpec


def from_har(path: str, default_auth_header_keys: Iterable[str] = ("authorization", "cookie")) -> list[RequestSpec]:
    """Parse a HAR file into RequestSpec objects."""
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)

    entries = data.get("log", {}).get("entries", [])
    specs: list[RequestSpec] = []
    for entry in entries:
        req = entry.get("request", {})
        method = req.get("method", "GET").upper()
        url = req.get("url", "")
        if not url:
            continue
        headers = {h["name"]: h["value"] for h in req.get("headers", []) if "name" in h}
        cookies = {c["name"]: c["value"] for c in req.get("cookies", []) if "name" in c}
        body = None
        post = req.get("postData")
        if post:
            body = post.get("text")
        specs.append(
            RequestSpec(
                method=method,
                url=url,
                headers=headers,
                cookies=cookies,
                body=body,
                auth_header_keys=[k for k in default_auth_header_keys if k.lower() != "cookie"],
            )
        )
    return specs


def from_raw_http(path: str, base_url: str) -> RequestSpec:
    """Parse a single raw HTTP request file (Burp-style) into a RequestSpec.

    ``base_url`` supplies scheme+host because raw requests use a relative path
    in the request line and a ``Host`` header.
    """
    with open(path, "r", encoding="utf-8", newline="") as fh:
        raw = fh.read()
    return parse_raw_http(raw, base_url)


def parse_raw_http(raw: str, base_url: str) -> RequestSpec:
    """Parse raw HTTP request text into a RequestSpec."""
    # Normalise line endings, then split headers from body on the blank line.
    normalized = raw.replace("\r\n", "\n")
    if "\n\n" in normalized:
        head, body = normalized.split("\n\n", 1)
    else:
        head, body = normalized, ""
    lines = [ln for ln in head.split("\n") if ln.strip() != ""]
    if not lines:
        raise ValueError("empty HTTP request")

    request_line = lines[0].split()
    if len(request_line) < 2:
        raise ValueError(f"malformed request line: {lines[0]!r}")
    method, path = request_line[0].upper(), request_line[1]

    headers: dict[str, str] = {}
    cookies: dict[str, str] = {}
    host = None
    for line in lines[1:]:
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        key, value = key.strip(), value.strip()
        if key.lower() == "host":
            host = value
        if key.lower() == "cookie":
            for pair in value.split(";"):
                if "=" in pair:
                    ck, cv = pair.split("=", 1)
                    cookies[ck.strip()] = cv.strip()
        else:
            headers[key] = value

    if host and "://" not in base_url:
        base_url = f"https://{host}"
    url = urljoin(base_url.rstrip("/") + "/", path.lstrip("/"))

    return RequestSpec(
        method=method,
        url=url,
        headers=headers,
        cookies=cookies,
        body=body.strip() or None,
        auth_header_keys=["authorization"],
        auth_cookie_keys=list(cookies.keys()),
    )


def from_config_requests(raw_requests: list[dict], base_url: str = "") -> list[RequestSpec]:
    """Build RequestSpec objects from inline config request definitions."""
    specs: list[RequestSpec] = []
    for item in raw_requests:
        url = item["url"]
        if base_url and "://" not in url:
            url = urljoin(base_url.rstrip("/") + "/", url.lstrip("/"))
        specs.append(
            RequestSpec(
                method=item.get("method", "GET").upper(),
                url=url,
                headers=dict(item.get("headers", {})),
                cookies=dict(item.get("cookies", {})),
                body=item.get("body"),
                owner=item.get("owner"),
                name=item.get("name", ""),
                auth_header_keys=list(item.get("auth_header_keys", ["authorization"])),
                auth_cookie_keys=list(item.get("auth_cookie_keys", [])),
            )
        )
    return specs
