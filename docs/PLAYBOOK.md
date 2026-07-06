# The IDOR / BAC Master Playbook

A practical, repeatable methodology for finding **Insecure Direct Object
Reference (IDOR)** and **Broken Access Control (BAC)** bugs, plus how the
toolkit in this repo automates the mechanical parts.

> **Scope & ethics.** Only test systems you own or are explicitly authorized to
> test (written scope, bug-bounty program, or your own staging). Authorization
> testing sends real requests as real identities and can read or modify data.
> Use non-production or seeded test data whenever possible.

---

## 1. What you are actually looking for

IDOR/BAC bugs all reduce to one broken invariant:

> **Same object reference + a different identity → should be denied, but isn't.**

Two flavours:

- **IDOR** — object-level authz. The endpoint trusts an object id
  (`/invoices/1001`) and doesn't check that the caller owns it.
- **BAC (broken access control)** — broader: missing function-level checks
  (a normal user hitting `/admin/*`), missing tenant isolation, forced
  browsing, method-based bypass (`GET` blocked but `PUT` allowed), etc.

OWASP puts **Broken Access Control at #1** in the Top 10, and IDOR is its most
common concrete instance.

---

## 2. The mental model (what the diagram means)

```
Test identities (user_a, user_b, admin, other-tenant)
        │  log in, get tokens/cookies
        ▼
Proxy / crawler (Burp, mitmproxy, browser)  ── captures real requests
        │
        ▼
Extract requests + object references (ids, uuids, org/tenant ids)
        │
        ▼
Replay engine: take user_a's request, send it with user_b's credentials
        │
        ▼
Comparator: did the non-owner succeed? did they get the owner's data?
        │
        ▼
Findings → triage → confirm → report
```

Burp (or any proxy) is only the **traffic collector**. The actual IDOR/BAC
logic lives in the **replay + compare** step, which is what this toolkit does.

---

## 3. Preparation

### 3.1 Create test identities

Create at least these, ideally with seeded, known-owned objects:

| Identity      | Purpose                                             |
|---------------|-----------------------------------------------------|
| `user_a`      | Owner of a known set of objects                     |
| `user_b`      | Different user, same role, owns different objects    |
| `other_tenant`| User in a different org/tenant (tests isolation)     |
| `low_priv`    | Lower role (e.g. read-only / member)                |
| `admin`       | Privileged; expected broad access (mark privileged) |
| _none_        | Unauthenticated baseline                             |

Record, for each: how to authenticate (token/cookie), and which object ids they
legitimately own.

### 3.2 Capture traffic

Log in as each identity and exercise the app through a proxy. Aim to cover:

- object-fetch endpoints (`GET /x/{id}`)
- mutations (`POST/PUT/PATCH/DELETE`)
- list/search endpoints (can leak cross-tenant rows)
- export/download/report endpoints
- anything with an id, uuid, email, filename, or tenant/org param

Export as **HAR** or save individual requests as **raw HTTP**. Both are
consumable by this toolkit (`har_files:` / `raw_http_files:` in config).

---

## 4. The test matrix

For every object-referencing request, replay it as every identity and record
the outcome. Fill in the *expected* policy first, then compare to *actual*.

| Request                       | user_a (owner) | user_b | other_tenant | low_priv | admin | unauth |
|-------------------------------|:--------------:|:------:|:------------:|:--------:|:-----:|:------:|
| `GET /api/invoices/1001`      | allow          | deny   | deny         | deny     | allow | deny   |
| `PUT /api/invoices/1001`      | allow          | deny   | deny         | deny     | allow | deny   |
| `GET /api/users/1001/profile` | allow          | deny   | deny         | deny     | allow | deny   |
| `GET /admin/reports`          | deny           | deny   | deny         | deny     | allow | deny   |

Any cell where **actual = allow** but **expected = deny** is a finding.

---

## 5. What to send (the attack variations)

For each captured request, try these systematically:

1. **Identity swap (core IDOR test).** Keep the object id, swap the credentials
   to a non-owner. *Automated by this toolkit.*
2. **ID substitution.** Keep the identity, change the id to one owned by
   someone else (`1001` → `2001`, increment/decrement, adjacent uuids).
3. **Cross-tenant.** Swap only the `org_id`/`tenant_id` while keeping a valid
   session in another tenant.
4. **Method swap.** If `GET` is protected, try `PUT/PATCH/DELETE`, or
   `POST` with `X-HTTP-Method-Override`.
5. **Parameter pollution & alternate locations.** Move the id between path,
   query, body, and headers; send it twice (`id=mine&id=victim`).
6. **Missing/blank auth.** Drop the token entirely (unauth baseline).
7. **Privilege downgrade.** Access admin/function-level routes as a normal user.
8. **Encoding & wrapping.** Try the id as string vs int, wrapped in an array,
   nested JSON, base64/hex if the app uses encoded ids.
9. **Predictable/guessable references.** Sequential ints, timestamps, weak
   uuids, hashes of known values.

---

## 6. Reading the results (classification)

For a non-owner replay, judge the response:

| Signal                                             | Verdict                        |
|----------------------------------------------------|--------------------------------|
| `200/201/204` **and** owner's data returned        | **Strong IDOR/BAC**            |
| `200` on a write (`PUT/PATCH/DELETE`)              | **Strong BAC (state change)**  |
| `200` but empty / generic / no sensitive data      | Investigate (maybe safe)       |
| `401` / `403`                                      | Correctly denied               |
| `404`                                              | Often a *masked* 403 — verify  |
| Owner denied but non-owner succeeds                | Very suspicious                |
| Timing/length differs between deny responses       | Possible oracle / info leak    |

**Beware false positives:** public objects, intentionally shared resources,
soft-deleted records, idempotent no-ops, and endpoints that return `200` with an
error body. Always confirm by inspecting the body.

---

## 7. How this toolkit automates steps 4–6

- `detect` finds the object references in each request (so you know which are
  worth testing).
- `run` performs the **identity swap** across all identities and the
  unauthenticated baseline, then the **comparator** classifies each response
  into findings, skipping identities you mark `privileged: true`.
- Reports come out as Markdown (for humans) and JSON (for CI/diffing).

```bash
python -m idor_bac.cli detect --config configs/example.yaml
python -m idor_bac.cli run    --config configs/example.yaml --out report
```

What it deliberately does **not** do: guess your business rules. It surfaces
strong candidates; a human confirms. ID-substitution and cross-tenant fuzzing
(steps 5.2–5.3) are best driven by populating each identity's `owned_ids` and
adding those requests to the config.

---

## 8. Continuous / regression use

Wire `run` into CI against staging so authz regressions are caught early:

- run after any change to auth, middleware, or routing
- fail the build on `high` findings (the CLI exits non-zero when high findings exist)
- diff today's JSON report against the baseline to spot new gaps

---

## 9. Confirming and reporting a real finding

A good report includes:

- endpoint + method, and the object referenced
- the owning identity vs. the identity that shouldn't have had access
- exact requests (redact secrets) and the responses proving data exposure or
  state change
- impact (what data / what action, at what scale — e.g. enumerable ids)
- remediation: enforce **object-level authorization on the server** for every
  request (check `resource.owner == current_user` or a policy layer), don't
  rely on unguessable ids, apply the check to **all** methods, and add
  tenant scoping to queries.

---

## 10. Quick checklist

- [ ] Test identities created, with known owned objects
- [ ] Traffic captured per identity (HAR / raw HTTP)
- [ ] Object-referencing requests identified (`detect`)
- [ ] Expected access matrix written down
- [ ] Identity-swap replay run (`run`)
- [ ] ID-substitution & cross-tenant variants tried
- [ ] Method-swap and unauth baseline tried
- [ ] Findings confirmed by inspecting response bodies
- [ ] False positives (public/shared objects) discarded
- [ ] Report written with reproduction + remediation
- [ ] Regression test wired into CI
