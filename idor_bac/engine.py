"""Replay engine: send a captured request as each configured identity.

The engine is transport-agnostic. By default it uses ``requests`` if it is
installed, but any callable matching ``Transport`` can be injected, which keeps
the engine unit-testable without touching the network.
"""

from __future__ import annotations

import hashlib
import time
from typing import Callable, Optional, Protocol

from .models import Identity, RequestSpec, ReplayResult


class _Response(Protocol):
    status_code: int
    text: str


Transport = Callable[[RequestSpec], "_Response"]


class RequestsTransport:
    """Default transport backed by the ``requests`` library."""

    def __init__(self, timeout: float = 15.0, verify_tls: bool = True, allow_redirects: bool = False):
        try:
            import requests  # noqa: F401
        except ImportError as exc:  # pragma: no cover - env dependent
            raise RuntimeError(
                "The 'requests' package is required for live testing. "
                "Install it with: pip install requests"
            ) from exc
        self.timeout = timeout
        self.verify_tls = verify_tls
        self.allow_redirects = allow_redirects
        self._session = None

    def __call__(self, spec: RequestSpec):
        import requests

        if self._session is None:
            self._session = requests.Session()
        return self._session.request(
            method=spec.method,
            url=spec.url,
            headers=spec.headers or None,
            cookies=spec.cookies or None,
            data=spec.body,
            timeout=self.timeout,
            verify=self.verify_tls,
            allow_redirects=self.allow_redirects,
        )


def apply_identity(spec: RequestSpec, identity: Optional[Identity]) -> RequestSpec:
    """Return a copy of ``spec`` with its auth replaced by ``identity``.

    Original auth headers/cookies named in ``spec.auth_header_keys`` /
    ``spec.auth_cookie_keys`` are stripped first so one identity's credentials
    never leak into another identity's replay.
    """
    headers = {
        k: v
        for k, v in spec.headers.items()
        if k.lower() not in {h.lower() for h in spec.auth_header_keys}
    }
    cookies = {
        k: v
        for k, v in spec.cookies.items()
        if k not in set(spec.auth_cookie_keys)
    }
    if identity is not None:
        headers.update(identity.headers)
        cookies.update(identity.cookies)

    return RequestSpec(
        method=spec.method,
        url=spec.url,
        headers=headers,
        cookies=cookies,
        body=spec.body,
        owner=spec.owner,
        name=spec.name,
        auth_header_keys=list(spec.auth_header_keys),
        auth_cookie_keys=list(spec.auth_cookie_keys),
    )


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", errors="replace")).hexdigest()


def send_as(
    spec: RequestSpec,
    identity: Optional[Identity],
    transport: Transport,
    snippet_len: int = 400,
) -> ReplayResult:
    """Send ``spec`` using ``identity``'s credentials via ``transport``."""
    prepared = apply_identity(spec, identity)
    identity_name = identity.name if identity else "unauthenticated"
    started = time.perf_counter()
    try:
        resp = transport(prepared)
    except Exception as exc:  # network/transport failure
        return ReplayResult(
            request_label=spec.label(),
            method=spec.method,
            url=spec.url,
            as_identity=identity_name,
            status_code=-1,
            elapsed_ms=(time.perf_counter() - started) * 1000,
            body_len=0,
            body_sha256="",
            error=f"{type(exc).__name__}: {exc}",
        )
    elapsed_ms = (time.perf_counter() - started) * 1000
    text = resp.text or ""
    return ReplayResult(
        request_label=spec.label(),
        method=spec.method,
        url=spec.url,
        as_identity=identity_name,
        status_code=int(resp.status_code),
        elapsed_ms=elapsed_ms,
        body_len=len(text),
        body_sha256=_sha256(text),
        body_snippet=text[:snippet_len],
    )


def replay_matrix(
    specs: list[RequestSpec],
    identities: list[Identity],
    transport: Transport,
    include_unauthenticated: bool = True,
) -> dict[str, dict[str, ReplayResult]]:
    """Send every request as every identity.

    Returns ``{request_label: {identity_name: ReplayResult}}``.
    """
    results: dict[str, dict[str, ReplayResult]] = {}
    for spec in specs:
        per_request: dict[str, ReplayResult] = {}
        for identity in identities:
            per_request[identity.name] = send_as(spec, identity, transport)
        if include_unauthenticated:
            per_request["unauthenticated"] = send_as(spec, None, transport)
        results[spec.label()] = per_request
    return results
