from idor_bac.models import Identity, RequestSpec
from idor_bac.engine import apply_identity, replay_matrix, send_as
from idor_bac.comparator import compare_matrix, compare_request


class FakeResponse:
    def __init__(self, status_code: int, text: str = ""):
        self.status_code = status_code
        self.text = text


def make_transport(rules):
    """rules: dict[(identity_header_value) -> FakeResponse] keyed by Authorization."""
    def transport(spec: RequestSpec):
        auth = spec.headers.get("Authorization", "")
        return rules.get(auth, FakeResponse(404, "not found"))
    return transport


def test_apply_identity_strips_original_auth():
    spec = RequestSpec(
        method="GET",
        url="http://x/api/invoices/1",
        headers={"Authorization": "Bearer OWNER", "Accept": "application/json"},
        auth_header_keys=["authorization"],
    )
    ident = Identity(name="user_b", headers={"Authorization": "Bearer USERB"})
    prepared = apply_identity(spec, ident)
    assert prepared.headers["Authorization"] == "Bearer USERB"
    assert prepared.headers["Accept"] == "application/json"


def test_idor_is_flagged_when_nonowner_reads_owner_data():
    spec = RequestSpec(
        method="GET",
        url="http://x/api/invoices/1001",
        owner="user_a",
        name="read invoice 1001",
        auth_header_keys=["authorization"],
    )
    identities = [
        Identity(name="user_a", headers={"Authorization": "Bearer A"}),
        Identity(name="user_b", headers={"Authorization": "Bearer B"}),
    ]
    # Both users get identical 200 bodies -> IDOR.
    transport = make_transport({
        "Bearer A": FakeResponse(200, '{"id":"1001","amount":100}'),
        "Bearer B": FakeResponse(200, '{"id":"1001","amount":100}'),
    })
    matrix = replay_matrix([spec], identities, transport, include_unauthenticated=False)
    findings = compare_matrix([spec], matrix)
    assert any(f.replay_identity == "user_b" for f in findings)
    idor = [f for f in findings if f.replay_identity == "user_b"][0]
    assert idor.kind == "unauthorized-read"
    assert idor.severity == "high"  # identical body


def test_secure_endpoint_produces_no_finding():
    spec = RequestSpec(
        method="GET",
        url="http://x/api/users/1001/profile",
        owner="user_a",
        auth_header_keys=["authorization"],
    )
    identities = [
        Identity(name="user_a", headers={"Authorization": "Bearer A"}),
        Identity(name="user_b", headers={"Authorization": "Bearer B"}),
    ]
    transport = make_transport({
        "Bearer A": FakeResponse(200, '{"user":"user_a"}'),
        "Bearer B": FakeResponse(403, '{"error":"forbidden"}'),
    })
    matrix = replay_matrix([spec], identities, transport, include_unauthenticated=False)
    findings = compare_matrix([spec], matrix)
    assert findings == []


def test_unauthorized_write_is_high_severity():
    spec = RequestSpec(
        method="PUT",
        url="http://x/api/invoices/1001",
        owner="user_a",
        body='{"amount": 1}',
        auth_header_keys=["authorization"],
    )
    identities = [
        Identity(name="user_a", headers={"Authorization": "Bearer A"}),
        Identity(name="user_b", headers={"Authorization": "Bearer B"}),
    ]
    transport = make_transport({
        "Bearer A": FakeResponse(200, '{"ok":true}'),
        "Bearer B": FakeResponse(200, '{"ok":true}'),
    })
    matrix = replay_matrix([spec], identities, transport, include_unauthenticated=False)
    findings = compare_matrix([spec], matrix)
    writes = [f for f in findings if f.replay_identity == "user_b"]
    assert writes and writes[0].kind == "unauthorized-write"
    assert writes[0].severity == "high"


def test_privileged_identity_success_not_flagged():
    spec = RequestSpec(
        method="GET",
        url="http://x/api/invoices/1001",
        owner="user_a",
        auth_header_keys=["authorization"],
    )
    identities = [
        Identity(name="user_a", headers={"Authorization": "Bearer A"}),
        Identity(name="admin", headers={"Authorization": "Bearer ADMIN"}, privileged=True),
    ]
    transport = make_transport({
        "Bearer A": FakeResponse(200, '{"id":"1001"}'),
        "Bearer ADMIN": FakeResponse(200, '{"id":"1001"}'),
    })
    matrix = replay_matrix([spec], identities, transport, include_unauthenticated=False)
    findings = compare_matrix([spec], matrix, privileged={"admin"})
    assert findings == []


def test_transport_error_is_captured():
    spec = RequestSpec(method="GET", url="http://x/api/invoices/1", owner="user_a")

    def boom(spec):
        raise ConnectionError("refused")

    result = send_as(spec, Identity(name="user_a"), boom)
    assert result.status_code == -1
    assert "ConnectionError" in (result.error or "")
