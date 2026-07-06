from idor_bac import detectors


def test_detects_integer_path_id():
    hits = detectors.find_path_ids("http://x/api/invoices/1001")
    kinds = {h["kind"] for h in hits}
    assert "integer-id" in kinds


def test_detects_uuid_path_id():
    u = "550e8400-e29b-41d4-a716-446655440000"
    hits = detectors.find_path_ids(f"http://x/api/objects/{u}")
    assert any(h["kind"] == "uuid" for h in hits)


def test_detects_query_named_param():
    hits = detectors.find_query_ids("http://x/api/data?user_id=5&q=hello")
    names = {h.get("name") for h in hits}
    assert "user_id" in names


def test_detects_email_in_body():
    hits = detectors.find_body_ids('{"email": "victim@example.com"}')
    assert any(h["kind"] == "email" for h in hits)


def test_is_testable_true_and_false():
    assert detectors.is_testable("http://x/api/invoices/1001") is True
    assert detectors.is_testable("http://x/api/health") is False


def test_short_number_not_flagged_as_id():
    # A single-digit segment shouldn't be treated as an object id.
    hits = detectors.find_path_ids("http://x/v/9")
    assert hits == []
