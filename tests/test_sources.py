from idor_bac import sources


RAW = (
    "GET /api/invoices/1001?ref=abc HTTP/1.1\r\n"
    "Host: target.example\r\n"
    "Authorization: Bearer OWNERTOKEN\r\n"
    "Cookie: session=xyz; theme=dark\r\n"
    "Accept: application/json\r\n"
    "\r\n"
)


def test_parse_raw_http_builds_absolute_url():
    spec = sources.parse_raw_http(RAW, base_url="")
    assert spec.method == "GET"
    assert spec.url == "https://target.example/api/invoices/1001?ref=abc"
    assert spec.headers["Authorization"] == "Bearer OWNERTOKEN"
    assert spec.cookies["session"] == "xyz"
    assert "authorization" in spec.auth_header_keys


def test_from_config_requests_joins_base_url():
    specs = sources.from_config_requests(
        [{"method": "get", "url": "/api/x/1", "owner": "user_a"}],
        base_url="http://127.0.0.1:8000",
    )
    assert specs[0].url == "http://127.0.0.1:8000/api/x/1"
    assert specs[0].method == "GET"
    assert specs[0].owner == "user_a"


def test_from_har(tmp_path):
    import json

    har = {
        "log": {
            "entries": [
                {
                    "request": {
                        "method": "GET",
                        "url": "http://h/api/invoices/1",
                        "headers": [{"name": "Authorization", "value": "Bearer T"}],
                        "cookies": [],
                    }
                }
            ]
        }
    }
    p = tmp_path / "c.har"
    p.write_text(json.dumps(har))
    specs = sources.from_har(str(p))
    assert len(specs) == 1
    assert specs[0].url == "http://h/api/invoices/1"
