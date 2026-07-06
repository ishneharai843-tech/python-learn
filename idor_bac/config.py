"""Load a scan configuration (identities + request sources + options).

The config can be YAML (if PyYAML is installed) or JSON. See
``configs/example.yaml`` for the full shape.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from typing import Any

from .models import Identity, RequestSpec
from . import sources


ENV_RE = re.compile(r"\$\{env:([A-Za-z_][A-Za-z0-9_]*)\}")


@dataclass
class ScanConfig:
    base_url: str = ""
    identities: list[Identity] = field(default_factory=list)
    requests: list[RequestSpec] = field(default_factory=list)
    include_unauthenticated: bool = True
    verify_tls: bool = True
    allow_redirects: bool = False
    timeout: float = 15.0


def _expand_env(value: Any) -> Any:
    """Recursively replace ``${env:VAR}`` markers so secrets stay out of files."""
    if isinstance(value, str):
        return ENV_RE.sub(lambda m: os.environ.get(m.group(1), ""), value)
    if isinstance(value, dict):
        return {k: _expand_env(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_expand_env(v) for v in value]
    return value


def load_raw(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as fh:
        text = fh.read()
    if path.endswith((".yaml", ".yml")):
        try:
            import yaml
        except ImportError as exc:  # pragma: no cover - env dependent
            raise RuntimeError(
                "PyYAML is required to read YAML configs. Install it with: "
                "pip install pyyaml (or use a .json config)."
            ) from exc
        data = yaml.safe_load(text)
    else:
        data = json.loads(text)
    return _expand_env(data or {})


def load(path: str) -> ScanConfig:
    data = load_raw(path)
    base_url = data.get("base_url", "")

    identities = [
        Identity(
            name=item["name"],
            headers=dict(item.get("headers", {})),
            cookies=dict(item.get("cookies", {})),
            owned_ids=dict(item.get("owned_ids", {})),
            note=item.get("note", ""),
            privileged=bool(item.get("privileged", False)),
        )
        for item in data.get("identities", [])
    ]

    specs: list[RequestSpec] = []
    if data.get("requests"):
        specs.extend(sources.from_config_requests(data["requests"], base_url=base_url))

    for har_path in data.get("har_files", []):
        specs.extend(sources.from_har(har_path))

    for raw_item in data.get("raw_http_files", []):
        if isinstance(raw_item, str):
            specs.append(sources.from_raw_http(raw_item, base_url))
        else:
            specs.append(
                sources.from_raw_http(raw_item["path"], raw_item.get("base_url", base_url))
            )

    return ScanConfig(
        base_url=base_url,
        identities=identities,
        requests=specs,
        include_unauthenticated=bool(data.get("include_unauthenticated", True)),
        verify_tls=bool(data.get("verify_tls", True)),
        allow_redirects=bool(data.get("allow_redirects", False)),
        timeout=float(data.get("timeout", 15.0)),
    )
