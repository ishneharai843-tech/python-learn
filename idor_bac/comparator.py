"""Turn replay results into IDOR/BAC findings.

The core heuristic of authorization-differential testing:

    same object reference + a DIFFERENT identity  ->  should be DENIED

If a non-owner identity gets a success response (especially one that looks
like the owner's response), that is a suspected IDOR/BAC.

These are *heuristics*: they surface strong candidates for a human to confirm,
not proof. Business-logic authorization rules can't be fully inferred, so this
module errs toward flagging and lets the reviewer discard false positives.
"""

from __future__ import annotations

from .models import RequestSpec, ReplayResult, Finding

SUCCESS_CODES = range(200, 300)
DENY_CODES = {401, 403}
WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def _is_success(status: int) -> bool:
    return status in SUCCESS_CODES


def _is_deny(status: int) -> bool:
    return status in DENY_CODES or status == 404  # 404 often used to mask 403


def _severity_for(method: str, similar_body: bool) -> str:
    if method.upper() in WRITE_METHODS:
        return "high"
    if similar_body:
        return "high"
    return "medium"


def compare_request(
    spec: RequestSpec,
    per_identity: dict[str, ReplayResult],
    owner: str | None = None,
    body_similarity_ratio: float = 0.9,
    privileged: set[str] | None = None,
) -> list[Finding]:
    """Compare one request's replay results across identities.

    ``owner`` (falling back to ``spec.owner``) is the identity expected to
    succeed. Every other non-privileged identity that also succeeds is a
    candidate finding. Identities named in ``privileged`` (e.g. admins) are
    expected to have broad access, so their successes are not reported.
    """
    owner = owner or spec.owner
    privileged = privileged or set()
    findings: list[Finding] = []

    owner_result = per_identity.get(owner) if owner else None
    owner_status = owner_result.status_code if owner_result else None

    for identity_name, result in per_identity.items():
        if identity_name == owner:
            continue
        if identity_name in privileged:
            continue
        if result.error:
            continue
        if not _is_success(result.status_code):
            continue

        # Non-owner got a success response -> candidate.
        similar_body = False
        reason_bits = [f"{identity_name} received HTTP {result.status_code}"]

        if owner_result and owner_result.body_sha256 and result.body_sha256:
            if owner_result.body_sha256 == result.body_sha256:
                similar_body = True
                reason_bits.append("response body is byte-identical to the owner's")
            elif _similar(owner_result, result, body_similarity_ratio):
                similar_body = True
                reason_bits.append("response body closely matches the owner's")

        if owner_status is not None and _is_deny(owner_status):
            # Owner itself was denied; a non-owner success is very suspicious.
            reason_bits.append(f"owner was denied (HTTP {owner_status})")

        if result.status_code in SUCCESS_CODES:
            kind = (
                "unauthorized-write"
                if spec.method.upper() in WRITE_METHODS
                else "unauthorized-read"
            )
        else:
            kind = "authz-anomaly"

        findings.append(
            Finding(
                severity=_severity_for(spec.method, similar_body),
                kind=kind,
                request_label=spec.label(),
                method=spec.method,
                url=spec.url,
                owner=owner,
                replay_identity=identity_name,
                owner_status=owner_status,
                replay_status=result.status_code,
                reason="; ".join(reason_bits),
                evidence={
                    "owner_body_len": owner_result.body_len if owner_result else None,
                    "replay_body_len": result.body_len,
                    "replay_body_snippet": result.body_snippet,
                    "similar_body": similar_body,
                },
            )
        )

    return findings


def _similar(a: ReplayResult, b: ReplayResult, ratio: float) -> bool:
    """Cheap body-similarity check based on length proximity.

    Byte-identical bodies are caught earlier by hash comparison; this catches
    "same shape, slightly different values" responses without needing to diff
    full bodies.
    """
    if a.body_len == 0 and b.body_len == 0:
        return False
    longer = max(a.body_len, b.body_len)
    shorter = min(a.body_len, b.body_len)
    if longer == 0:
        return False
    return (shorter / longer) >= ratio


def compare_matrix(
    specs: list[RequestSpec],
    matrix: dict[str, dict[str, ReplayResult]],
    privileged: set[str] | None = None,
) -> list[Finding]:
    """Compare all requests and return the aggregated findings."""
    by_label = {spec.label(): spec for spec in specs}
    findings: list[Finding] = []
    for label, per_identity in matrix.items():
        spec = by_label.get(label)
        if spec is None:
            continue
        findings.extend(compare_request(spec, per_identity, privileged=privileged))
    findings.sort(key=lambda f: {"high": 0, "medium": 1, "low": 2, "info": 3}.get(f.severity, 9))
    return findings
