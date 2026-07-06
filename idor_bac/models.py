"""Core data models for the IDOR/BAC engine.

These are plain dataclasses so the engine stays easy to test and serialize
without pulling in a heavy framework.
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any, Optional


@dataclass
class Identity:
    """A test identity (a role / account used during testing).

    Exactly one authentication mechanism is expected to be populated, but the
    engine simply merges whatever is provided into the outgoing request.

    Attributes:
        name: A stable label, e.g. ``user_a``, ``user_b``, ``admin``.
        headers: Auth headers to inject, e.g. ``{"Authorization": "Bearer ..."}``.
        cookies: Auth cookies to inject, e.g. ``{"session": "..."}``.
        owned_ids: Object identifiers this identity legitimately owns. Used to
            build cross-user replay tests (replay another user's owned IDs with
            this identity's credentials).
        note: Free-form description.
    """

    name: str
    headers: dict[str, str] = field(default_factory=dict)
    cookies: dict[str, str] = field(default_factory=dict)
    owned_ids: dict[str, list[str]] = field(default_factory=dict)
    note: str = ""
    # A privileged identity (e.g. admin/superuser) is EXPECTED to access other
    # users' objects, so its successful replays are not reported as findings.
    privileged: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class RequestSpec:
    """A single captured HTTP request to be replayed.

    The ``owner`` names the identity that originally produced/owns this request
    (i.e. the request is expected to succeed for ``owner``). The engine will
    replay it as OTHER identities and compare the results.
    """

    method: str
    url: str
    headers: dict[str, str] = field(default_factory=dict)
    cookies: dict[str, str] = field(default_factory=dict)
    body: Optional[str] = None
    owner: Optional[str] = None
    name: str = ""
    # Names of header/cookie keys that carry authentication. These are stripped
    # before injecting a replay identity's own auth so credentials don't leak
    # across identities.
    auth_header_keys: list[str] = field(default_factory=list)
    auth_cookie_keys: list[str] = field(default_factory=list)

    def label(self) -> str:
        return self.name or f"{self.method} {self.url}"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ReplayResult:
    """The outcome of sending one request as one identity."""

    request_label: str
    method: str
    url: str
    as_identity: str
    status_code: int
    elapsed_ms: float
    body_len: int
    body_sha256: str
    body_snippet: str = ""
    error: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Finding:
    """A suspected IDOR/BAC issue produced by comparing replay results."""

    severity: str  # "high" | "medium" | "low" | "info"
    kind: str  # e.g. "unauthorized-read", "unauthorized-write", "no-authz-diff"
    request_label: str
    method: str
    url: str
    owner: Optional[str]
    replay_identity: str
    owner_status: Optional[int]
    replay_status: Optional[int]
    reason: str
    evidence: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
