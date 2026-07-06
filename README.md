# IDOR / BAC Master Toolkit

A small, dependency-light **authorization-differential testing** toolkit for
finding **IDOR** (Insecure Direct Object Reference) and **BAC** (Broken Access
Control) vulnerabilities — plus a [master playbook](docs/PLAYBOOK.md) for the
methodology around it.

The core idea:

> **Same object reference + a different identity → should be denied.**
> If a non-owner gets a success response (especially the owner's data), that's a
> suspected IDOR/BAC.

A proxy like **Burp Suite Pro** (via its REST API / MCP server), mitmproxy, or
your browser is the *traffic collector*. This toolkit is the *replay + compare*
engine that turns captured requests into findings.

> ⚠️ **Authorized use only.** Run this against systems you own or are explicitly
> permitted to test. It sends real requests as real identities and can read or
> modify data. Prefer staging / seeded test data.

---

## How it works

```
identities (user_a, user_b, admin, unauth)
        │
        ▼
requests captured from a proxy  ──►  detect object references (ids, uuids, ...)
        │
        ▼
replay each request as every identity  ──►  compare responses
        │
        ▼
findings (Markdown + JSON report)
```

- **Detect** — locate object references (integer ids, UUIDs, Mongo ids, emails,
  `*_id`/`org`/`tenant` params) in path/query/body.
- **Replay** — send each captured request as every configured identity, with
  the original auth stripped so credentials never leak between identities.
- **Compare** — flag non-owner successes; byte-identical or same-shape bodies
  and successful writes are `high` severity. `privileged` identities (admins)
  are expected to succeed and aren't reported.
- **Report** — human-readable Markdown and machine-readable JSON for CI.

See [`docs/PLAYBOOK.md`](docs/PLAYBOOK.md) for the full methodology, attack
variations, and triage guidance.

---

## Install

```bash
pip install -r requirements.txt
```

Runtime needs `requests` and `PyYAML`. `flask` is optional (only mentioned for
context; the bundled demo uses the standard library and needs nothing extra).

---

## Quick start (bundled demo)

The repo ships a self-contained demo target with one **vulnerable** endpoint and
one **secure** one, so you can see the toolkit work end to end without any real
target.

```bash
# 1. Start the demo target (stdlib only)
python demo/vulnerable_app.py --port 8000

# 2. In another shell: see which requests reference objects
python -m idor_bac.cli detect --config configs/demo.yaml

# 3. Run the authorization-differential scan
python -m idor_bac.cli run --config configs/demo.yaml --out report
```

Expected result: **2 high findings** — `user_b` can read *and* update
`user_a`'s invoice (the IDOR endpoint). The secured profile endpoint and the
privileged `admin` produce **no** findings.

---

## Using it against your own target

1. Copy `configs/example.yaml` and fill in your `base_url` and identities. Keep
   secrets out of the file — use `${env:VAR}` markers and export the tokens:

   ```bash
   export USER_A_TOKEN=... USER_B_TOKEN=... ADMIN_TOKEN=...
   ```

2. Add requests. Either list them inline (with an `owner:`), or point at proxy
   exports:

   ```yaml
   har_files:
     - "captures/user_a.har"
   raw_http_files:
     - "captures/get_invoice.txt"   # Burp "Copy to file" / Repeater format
   ```

3. Mark admin-type accounts `privileged: true` so their expected access isn't
   reported.

4. Run:

   ```bash
   python -m idor_bac.cli run --config configs/your.yaml --out report
   ```

   Exit code is non-zero when any `high` finding exists — handy for CI gating.

---

## Where Burp Pro fits

- Use Burp's proxy/crawler/scanner to **capture** authenticated traffic per
  identity, then **export HAR** or save **raw HTTP** requests for this toolkit.
- Burp's REST API / MCP server can automate starting crawls and pulling
  requests; feed those into `har_files` / `raw_http_files`.
- Burp Scanner finds generic issues; this toolkit adds the **cross-identity
  authorization** logic Burp can't infer on its own.

---

## Project layout

```
idor_bac/
  models.py       # Identity, RequestSpec, ReplayResult, Finding
  detectors.py    # find object references (ids/uuids/emails/params)
  sources.py      # load requests from HAR / raw HTTP / config
  engine.py       # replay: send each request as each identity (pluggable transport)
  comparator.py   # classify responses into findings
  report.py       # Markdown + JSON reports
  config.py       # YAML/JSON config loader with ${env:VAR} expansion
  cli.py          # `detect` and `run` commands
configs/          # example.yaml, demo.yaml
demo/             # vulnerable_app.py (stdlib demo target)
docs/PLAYBOOK.md  # the master methodology
tests/            # unit tests (offline, no network)
```

---

## Tests

```bash
python -m pytest -q
```

The engine uses a pluggable transport, so tests run fully offline (no network).

---

## Limitations

This tool surfaces **strong candidates**, not proof. It cannot infer your
business authorization rules, so:

- confirm every finding by inspecting the response body;
- expect false positives for genuinely public/shared objects;
- drive ID-substitution and cross-tenant tests by populating `owned_ids` and
  adding those requests to your config.
