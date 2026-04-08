"""Replay evaluator for reward evidence audits."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .contracts import ACCESS_STATE_ORDER, INPUT_CONTRACTS, VERDICT_CONTRACT


@dataclass
class AuditVerdict:
    schema_family: str
    schema_version: str
    scenario_id: str
    task_id: str
    reward_id: str
    verdict: str
    reason_codes: list[str]
    check_traces: list[dict[str, Any]]
    input_summary_hash: str


def load_fixture(path: str | Path) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def verdict_to_dict(verdict: AuditVerdict) -> dict[str, Any]:
    return asdict(verdict)


def _input_summary_hash(bundle: dict[str, Any]) -> str:
    canonical = json.dumps(bundle, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _validate_contract(payload: dict[str, Any], contract_name: str) -> list[str]:
    contract = INPUT_CONTRACTS[contract_name]
    errors: list[str] = []
    if payload.get("schema_family") != contract["schema_family"]:
        errors.append(f"{contract_name}.schema_family")
    if payload.get("schema_version") != contract["schema_version"]:
        errors.append(f"{contract_name}.schema_version")
    for field in contract["required_fields"]:
        if field not in payload:
            errors.append(f"{contract_name}.{field}")
    return errors


def _trace(name: str, status: str, reason_code: str, detail: dict[str, Any]) -> dict[str, Any]:
    return {
        "check": name,
        "status": status,
        "reason_code": reason_code,
        "detail": detail,
    }


def _schema_verdict(bundle: dict[str, Any]) -> tuple[list[str], list[dict[str, Any]]]:
    errors: list[str] = []
    errors.extend(_validate_contract(bundle["rewarded_task_record"], "rewarded_task_record"))
    errors.extend(_validate_contract(bundle["verification_requirement"], "verification_requirement"))
    errors.extend(_validate_contract(bundle["public_artifact_metadata"], "public_artifact_metadata"))
    errors.extend(
        _validate_contract(
            bundle["contributor_authorization_snapshot"],
            "contributor_authorization_snapshot",
        )
    )

    if errors:
        reason_codes = ["SCHEMA_INVALID", "VERSION_UNSUPPORTED"]
        traces = [
            _trace(
                "contract_validation",
                "fail",
                "SCHEMA_INVALID",
                {"invalid_fields": errors},
            )
        ]
        return reason_codes, traces

    return [], [
        _trace(
            "contract_validation",
            "pass",
            "PUBLIC_EVIDENCE_OK",
            {"validated_contracts": list(INPUT_CONTRACTS.keys())},
        )
    ]


def _evaluate_evidence_presence(
    requirement: dict[str, Any],
    artifact: dict[str, Any],
) -> tuple[str, dict[str, Any]]:
    required = bool(requirement.get("require_public_artifact"))
    present = bool(artifact.get("declared_present"))

    if required and not present:
        return "PUBLIC_EVIDENCE_MISSING", _trace(
            "evidence_presence",
            "fail",
            "PUBLIC_EVIDENCE_MISSING",
            {"required": required, "declared_present": present, "url": artifact.get("url")},
        )

    return "PUBLIC_EVIDENCE_OK", _trace(
        "evidence_presence",
        "pass",
        "PUBLIC_EVIDENCE_OK",
        {"required": required, "declared_present": present, "artifact_id": artifact.get("artifact_id")},
    )


def _evaluate_public_access(
    requirement: dict[str, Any],
    artifact: dict[str, Any],
) -> tuple[str, dict[str, Any]]:
    required_state = requirement.get("minimum_access_state", "public")
    actual_state = artifact.get("access_state", "missing")
    required_rank = ACCESS_STATE_ORDER.get(required_state, 999)
    actual_rank = ACCESS_STATE_ORDER.get(actual_state, -1)

    if actual_state == "unfetchable":
        return "PUBLIC_EVIDENCE_UNFETCHABLE", _trace(
            "public_accessibility",
            "fail",
            "PUBLIC_EVIDENCE_UNFETCHABLE",
            {"required_state": required_state, "actual_state": actual_state, "url": artifact.get("url")},
        )

    if actual_rank < required_rank:
        return "PUBLIC_EVIDENCE_NOT_PUBLIC", _trace(
            "public_accessibility",
            "fail",
            "PUBLIC_EVIDENCE_NOT_PUBLIC",
            {"required_state": required_state, "actual_state": actual_state, "url": artifact.get("url")},
        )

    return "PUBLIC_EVIDENCE_OK", _trace(
        "public_accessibility",
        "pass",
        "PUBLIC_EVIDENCE_OK",
        {"required_state": required_state, "actual_state": actual_state, "url": artifact.get("url")},
    )


def _evaluate_authorization(
    record: dict[str, Any],
    requirement: dict[str, Any],
    snapshot: dict[str, Any],
) -> tuple[list[str], list[dict[str, Any]]]:
    reasons: list[str] = []
    traces: list[dict[str, Any]] = []

    if record.get("contributor_id") != snapshot.get("contributor_id"):
        reasons.append("CONTRIBUTOR_ID_MISMATCH")
        traces.append(
            _trace(
                "authorization_identity",
                "fail",
                "CONTRIBUTOR_ID_MISMATCH",
                {
                    "record_contributor_id": record.get("contributor_id"),
                    "snapshot_contributor_id": snapshot.get("contributor_id"),
                },
            )
        )
    else:
        traces.append(
            _trace(
                "authorization_identity",
                "pass",
                "AUTHORIZATION_OK",
                {"contributor_id": record.get("contributor_id")},
            )
        )

    required_state = requirement.get("required_authorization_state")
    actual_state = snapshot.get("authorization_state")
    if not snapshot.get("authorized") or actual_state != required_state:
        reasons.append("AUTHORIZATION_MISMATCH")
        traces.append(
            _trace(
                "authorization_state",
                "fail",
                "AUTHORIZATION_MISMATCH",
                {"required_state": required_state, "actual_state": actual_state},
            )
        )
    else:
        traces.append(
            _trace(
                "authorization_state",
                "pass",
                "AUTHORIZATION_OK",
                {"required_state": required_state, "actual_state": actual_state},
            )
        )

    allowed_task_types = set(snapshot.get("authorized_task_types", []))
    if record.get("task_type") not in allowed_task_types:
        reasons.append("TASK_TYPE_NOT_AUTHORIZED")
        traces.append(
            _trace(
                "authorization_scope",
                "fail",
                "TASK_TYPE_NOT_AUTHORIZED",
                {
                    "task_type": record.get("task_type"),
                    "authorized_task_types": sorted(allowed_task_types),
                },
            )
        )
    else:
        traces.append(
            _trace(
                "authorization_scope",
                "pass",
                "AUTHORIZATION_OK",
                {"task_type": record.get("task_type")},
            )
        )

    return reasons, traces


def evaluate(bundle: dict[str, Any]) -> AuditVerdict:
    record = bundle["rewarded_task_record"]
    requirement = bundle["verification_requirement"]
    artifact = bundle["public_artifact_metadata"]
    snapshot = bundle["contributor_authorization_snapshot"]

    reason_codes, check_traces = _schema_verdict(bundle)
    if reason_codes:
        verdict = "integrity_risk"
    else:
        evidence_reason, evidence_trace = _evaluate_evidence_presence(requirement, artifact)
        check_traces.append(evidence_trace)

        access_reason = "PUBLIC_EVIDENCE_OK"
        if evidence_reason == "PUBLIC_EVIDENCE_OK":
            access_reason, access_trace = _evaluate_public_access(requirement, artifact)
            check_traces.append(access_trace)

        auth_reasons, auth_traces = _evaluate_authorization(record, requirement, snapshot)
        check_traces.extend(auth_traces)

        failing_reasons = [
            reason
            for reason in [evidence_reason, access_reason, *auth_reasons]
            if reason != "PUBLIC_EVIDENCE_OK"
        ]

        evidence_failures = {
            "PUBLIC_EVIDENCE_MISSING",
            "PUBLIC_EVIDENCE_UNFETCHABLE",
            "PUBLIC_EVIDENCE_NOT_PUBLIC",
        }
        authorization_failures = {
            "AUTHORIZATION_MISMATCH",
            "TASK_TYPE_NOT_AUTHORIZED",
            "CONTRIBUTOR_ID_MISMATCH",
        }

        if any(reason in evidence_failures for reason in failing_reasons):
            verdict = "integrity_risk"
        elif any(reason in authorization_failures for reason in failing_reasons):
            verdict = "hold_review"
        else:
            verdict = "pass"
            failing_reasons = ["PUBLIC_EVIDENCE_OK", "AUTHORIZATION_OK"]

        reason_codes = list(dict.fromkeys(failing_reasons))

    return AuditVerdict(
        schema_family=VERDICT_CONTRACT["schema_family"],
        schema_version=VERDICT_CONTRACT["schema_version"],
        scenario_id=record.get("scenario_id", "unknown"),
        task_id=record.get("task_id", "unknown"),
        reward_id=record.get("reward_id", "unknown"),
        verdict=verdict,
        reason_codes=reason_codes,
        check_traces=check_traces,
        input_summary_hash=_input_summary_hash(bundle),
    )


def build_audit_event(verdict: AuditVerdict) -> dict[str, Any]:
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "schema_family": "reward_evidence_audit_event",
        "schema_version": "1.0",
        "scenario_id": verdict.scenario_id,
        "task_id": verdict.task_id,
        "reward_id": verdict.reward_id,
        "verdict": verdict.verdict,
        "reason_codes": verdict.reason_codes,
        "input_summary_hash": verdict.input_summary_hash,
    }
