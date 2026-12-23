"""CORE-CLOSURE-001: Controlled staging preflight & validation script (stops safely on failure)."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import sys
import yaml

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))


class _StrictSafeLoader(yaml.SafeLoader):
    pass


def _no_duplicate_keys(loader, node, deep=False):
    seen = set()
    for key_node, _ in node.value:
        if key_node.tag == "tag:yaml.org,2002:merge":
            continue
        k = loader.construct_object(key_node, deep=deep)
        if k in seen:
            raise yaml.constructor.ConstructorError(
                "while constructing a mapping",
                node.start_mark,
                f"found duplicate key {k!r}",
                key_node.start_mark,
            )
        seen.add(k)
    return loader.construct_mapping(node, deep=deep)


_StrictSafeLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _no_duplicate_keys)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--allow-testing", action="store_true", help="Allow testing environment for local verification")
    args = parser.parse_args()

    env = os.environ.get("ENVIRONMENT", "").strip()
    if env == "production":
        print("BLOCKED: Production activation requires separate authorization.", file=sys.stderr)
        return 2
    if env not in ({"staging", "testing"} if args.allow_testing else {"staging"}):
        print(f"FAIL: Unexpected ENVIRONMENT={env!r}", file=sys.stderr)
        return 1

    # Strict YAML duplicate-key check across Compose & CI workflows
    for rel in [
        "infrastructure/docker/docker-compose.yml",
        "infrastructure/docker/docker-compose.staging.yml",
        "infrastructure/monitoring/prometheus.yml",
        "infrastructure/monitoring/alerts.yml",
        ".github/workflows/security.yml",
        ".github/workflows/staging-deploy.yml",
    ]:
        yaml.load((ROOT / rel).read_text(encoding="utf-8"), Loader=_StrictSafeLoader)

    if env == "staging":
        for var in ("SECRET_KEY", "DATABASE_URL", "OTP_PEPPER"):
            if not os.environ.get(var):
                print(f"FAIL: Missing required staging setting {var}", file=sys.stderr)
                return 1
        if os.environ.get("SMS_PROVIDER") == "mock":
            print("FAIL: Mock SMS provider is not permitted in staging mode", file=sys.stderr)
            return 1

    from alembic.config import Config
    from alembic.script import ScriptDirectory

    os.chdir(BACKEND)
    cfg = Config("alembic.ini")
    script = ScriptDirectory.from_config(cfg)
    heads = script.get_heads()
    if len(heads) != 1 or heads[0] != "0037_clinical_acceptance":
        print(f"FAIL: Expected single head 0037_clinical_acceptance, found {heads}", file=sys.stderr)
        return 1
    print(f"PREFLIGHT_OK: single_alembic_head={heads[0]} environment={env} yaml_strict=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
