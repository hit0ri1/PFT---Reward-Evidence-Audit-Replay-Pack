"""Compact input and output contracts for replay fixtures."""

from __future__ import annotations

INPUT_CONTRACTS = {
    "rewarded_task_record": {
        "schema_family": "rewarded_task_record",
        "schema_version": "1.0",
        "required_fields": [
            "schema_family",
            "schema_version",
            "scenario_id",
            "task_id",
            "reward_id",
            "task_type",
            "reward_status",
            "contributor_id",
            "completed_at",
        ],
    },
    "verification_requirement": {
        "schema_family": "verification_requirement",
        "schema_version": "1.0",
        "required_fields": [
            "schema_family",
            "schema_version",
            "require_public_artifact",
            "minimum_access_state",
            "required_authorization_state",
        ],
    },
    "public_artifact_metadata": {
        "schema_family": "public_artifact_metadata",
        "schema_version": "1.0",
        "required_fields": [
            "schema_family",
            "schema_version",
            "artifact_id",
            "url",
            "declared_present",
            "access_state",
        ],
    },
    "contributor_authorization_snapshot": {
        "schema_family": "contributor_authorization_snapshot",
        "schema_version": "1.0",
        "required_fields": [
            "schema_family",
            "schema_version",
            "snapshot_id",
            "contributor_id",
            "authorized",
            "authorization_state",
            "authorized_task_types",
            "captured_at",
        ],
    },
}

ACCESS_STATE_ORDER = {
    "missing": 0,
    "private": 1,
    "unfetchable": 1,
    "public": 2,
}

VERDICT_CONTRACT = {
    "schema_family": "reward_evidence_audit_verdict",
    "schema_version": "1.0",
    "decision_enum": ["pass", "hold_review", "integrity_risk"],
    "reason_codes": [
        "PUBLIC_EVIDENCE_OK",
        "PUBLIC_EVIDENCE_MISSING",
        "PUBLIC_EVIDENCE_UNFETCHABLE",
        "PUBLIC_EVIDENCE_NOT_PUBLIC",
        "AUTHORIZATION_OK",
        "AUTHORIZATION_MISMATCH",
        "TASK_TYPE_NOT_AUTHORIZED",
        "CONTRIBUTOR_ID_MISMATCH",
        "SCHEMA_INVALID",
        "VERSION_UNSUPPORTED",
    ],
}
