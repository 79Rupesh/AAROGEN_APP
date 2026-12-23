"""RELEASE-001 distribution boundary. No flags, credentials or approval uploads grant a release."""

import argparse
import json

REQUIRED = (
    "clinical_professional",
    "laboratory_policy",
    "privacy",
    "legal",
    "independent_security",
    "live_providers",
    "production_payments",
    "physical_android",
    "windows_workstation",
    "laboratory_equipment",
    "production_infrastructure",
    "backup_disaster_recovery",
    "production_signing",
    "controlled_pilot",
    "organizational_authorization",
)
MODES = ("development", "demonstration", "sandbox", "staging", "production")


def evaluate(mode: str, environment: str) -> dict:
    """Only isolated non-deployment checks can pass in this source revision."""
    if mode not in MODES:
        raise ValueError("Unknown release target")
    issues = []
    if mode == "development" and environment != "development":
        issues.append("development_environment_required")
    if mode in ("demonstration", "sandbox") and environment != "testing":
        issues.append("synthetic_testing_environment_required")
    if mode == "staging":
        issues.extend(
            (
                "protected_staging_approval",
                "private_infrastructure_acceptance",
                "backup_and_rollback_rehearsal",
                "signed_staging_manifest",
            )
        )
    if mode == "production":
        # No trusted evidence verifier or approved release policy has been provisioned.
        issues.extend(REQUIRED)
        issues.append("independent_evidence_verification")
    return {
        "target": mode,
        "status": "BLOCKED" if issues else "LOCAL_ONLY",
        "deployment_authorized": False,
        "missing": issues,
    }


def require_runtime(environment: str) -> None:
    target = {
        "development": "development",
        "testing": "sandbox",
        "staging": "staging",
        "production": "production",
    }.get(environment)
    if not target or evaluate(target, environment)["missing"]:
        raise RuntimeError(
            "RELEASE-001 deployment blocked. Independent release approval required."
        )


if __name__ == "__main__":
    import os

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=MODES)
    decision = evaluate(parser.parse_args().target, os.environ.get("ENVIRONMENT", ""))
    print(json.dumps(decision, sort_keys=True))
    raise SystemExit(2 if decision["missing"] else 0)
