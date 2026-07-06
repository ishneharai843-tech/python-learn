"""Command-line entry point for the IDOR/BAC master toolkit.

Usage:
    python -m idor_bac.cli run    --config configs/example.yaml [--out report]
    python -m idor_bac.cli detect --config configs/example.yaml
"""

from __future__ import annotations

import argparse
import sys

from . import detectors, report
from .config import load
from .engine import RequestsTransport, replay_matrix
from .comparator import compare_matrix


BANNER = (
    "idor_bac - authorization-differential testing for IDOR/BAC.\n"
    "Use ONLY against systems you own or are explicitly authorized to test.\n"
)


def _cmd_detect(args) -> int:
    cfg = load(args.config)
    print(f"Loaded {len(cfg.requests)} request(s), {len(cfg.identities)} identity(ies).\n")
    testable = 0
    for spec in cfg.requests:
        hits = detectors.detect(spec.url, spec.body)
        marker = "TESTABLE" if hits else "skip    "
        if hits:
            testable += 1
        print(f"[{marker}] {spec.method} {spec.url}")
        for h in hits:
            loc = h.get("location")
            desc = h.get("name") or h.get("index")
            print(f"            - {loc}:{desc} = {h.get('value')} ({h.get('kind')})")
    print(f"\n{testable}/{len(cfg.requests)} request(s) reference an object and are worth cross-user testing.")
    return 0


def _cmd_run(args) -> int:
    cfg = load(args.config)
    if not cfg.identities:
        print("error: config has no identities to test with.", file=sys.stderr)
        return 2
    if not cfg.requests:
        print("error: config has no requests to replay.", file=sys.stderr)
        return 2

    transport = RequestsTransport(
        timeout=cfg.timeout,
        verify_tls=cfg.verify_tls,
        allow_redirects=cfg.allow_redirects,
    )

    print(f"Replaying {len(cfg.requests)} request(s) as "
          f"{len(cfg.identities)} identity(ies)"
          f"{' + unauthenticated' if cfg.include_unauthenticated else ''} ...")
    matrix = replay_matrix(
        cfg.requests,
        cfg.identities,
        transport,
        include_unauthenticated=cfg.include_unauthenticated,
    )
    privileged = {i.name for i in cfg.identities if i.privileged}
    findings = compare_matrix(cfg.requests, matrix, privileged=privileged)

    md = report.to_markdown(findings, matrix)
    js = report.to_json(findings, matrix)

    if args.out:
        md_path = f"{args.out}.md"
        json_path = f"{args.out}.json"
        with open(md_path, "w", encoding="utf-8") as fh:
            fh.write(md)
        with open(json_path, "w", encoding="utf-8") as fh:
            fh.write(js)
        print(f"\nWrote {md_path} and {json_path}")
    else:
        print("\n" + md)

    high = sum(1 for f in findings if f.severity == "high")
    print(f"\nDone. {len(findings)} finding(s), {high} high severity.")
    return 1 if high else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="idor_bac", description=BANNER)
    sub = parser.add_subparsers(dest="command", required=True)

    p_run = sub.add_parser("run", help="Replay requests across identities and report findings.")
    p_run.add_argument("--config", required=True, help="Path to YAML/JSON scan config.")
    p_run.add_argument("--out", help="Output file prefix (writes <out>.md and <out>.json).")
    p_run.set_defaults(func=_cmd_run)

    p_detect = sub.add_parser("detect", help="Show detected object references without sending traffic.")
    p_detect.add_argument("--config", required=True, help="Path to YAML/JSON scan config.")
    p_detect.set_defaults(func=_cmd_detect)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
