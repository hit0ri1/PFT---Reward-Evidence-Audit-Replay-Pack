# PFT - Reward Evidence Audit Replay Pack

Small Python replay pack for post-reward auditability. It replays rewarded task records against declared verification requirements, public artifact availability, and contributor authorization snapshots, then emits machine-readable verdicts for `pass`, `hold_review`, or `integrity_risk`.

## Input Contract

Each fixture is one JSON object with four compact records:

- `rewarded_task_record`
- `verification_requirement`
- `public_artifact_metadata`
- `contributor_authorization_snapshot`

All four objects include:

- `schema_family`
- `schema_version`

Current contract version is `1.0`.

## Output Contract

The evaluator emits a `reward_evidence_audit_verdict` with:

- `schema_family`
- `schema_version`
- `scenario_id`
- `task_id`
- `reward_id`
- `verdict`: `pass | hold_review | integrity_risk`
- `reason_codes`
- `check_traces`
- `input_summary_hash`

Primary reason codes used in this pack:

- `PUBLIC_EVIDENCE_OK`
- `PUBLIC_EVIDENCE_MISSING`
- `PUBLIC_EVIDENCE_UNFETCHABLE`
- `PUBLIC_EVIDENCE_NOT_PUBLIC`
- `AUTHORIZATION_MISMATCH`
- `TASK_TYPE_NOT_AUTHORIZED`
- `CONTRIBUTOR_ID_MISMATCH`

## Replay Fixtures

The `fixtures/` directory includes three scenarios:

- `clean_public_proof.json`: returns `pass`
- `evidence_gap_unverifiable.json`: returns `integrity_risk`
- `authorization_mismatch_hold.json`: returns `hold_review`

## Audit Events

Each replay can append one JSONL audit event with:

- `timestamp`
- `scenario_id`
- `task_id`
- `reward_id`
- `verdict`
- `reason_codes`
- `input_summary_hash`

The bundled demo writes append-only lines to `outputs/audit_events.jsonl` and also writes one verdict JSON file per fixture plus `outputs/demo_output.json`.

## Usage

Run one fixture:

```bash
python -m pft_reward_evidence_audit.cli evaluate fixtures/clean_public_proof.json --audit-log outputs/manual_audit.jsonl
```

Run the full replay pack:

```bash
python -m pft_reward_evidence_audit.cli demo
```

Summarize replay results:

```bash
python -m pft_reward_evidence_audit.cli summary
```

## Demo Outputs

Expected bundled demo coverage:

- at least one `pass`
- one `integrity_risk` for missing public evidence
- one `hold_review` for contributor authorization mismatch
- multiple appended JSONL audit lines in `outputs/audit_events.jsonl`

## Publishing Note

This repo is ready to push to a public code host. Publishing the public URL itself requires network access outside this workspace.
