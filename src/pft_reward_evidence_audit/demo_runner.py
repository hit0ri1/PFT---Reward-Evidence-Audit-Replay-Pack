"""Run the bundled replay fixtures and emit demo artifacts."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

from .audit import append_jsonl
from .evaluator import build_audit_event, evaluate, load_fixture, verdict_to_dict

FIXTURE_NAMES = [
    "clean_public_proof.json",
    "evidence_gap_unverifiable.json",
    "authorization_mismatch_hold.json",
]


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def fixture_dir() -> Path:
    return repo_root() / "fixtures"


def outputs_dir() -> Path:
    return repo_root() / "outputs"


def summarize_verdicts(verdicts: list[dict[str, Any]]) -> dict[str, Any]:
    verdict_counter = Counter(item["verdict"] for item in verdicts)
    reason_counter = Counter()
    for item in verdicts:
        reason_counter.update(item["reason_codes"])

    return {
        "by_verdict": dict(sorted(verdict_counter.items())),
        "by_reason_code": dict(sorted(reason_counter.items())),
    }


def run_demo() -> dict[str, Any]:
    outputs = outputs_dir()
    outputs.mkdir(parents=True, exist_ok=True)
    audit_path = outputs / "audit_events.jsonl"
    if audit_path.exists():
        audit_path.unlink()

    replay_results: list[dict[str, Any]] = []
    for fixture_name in FIXTURE_NAMES:
        fixture_path = fixture_dir() / fixture_name
        verdict = evaluate(load_fixture(fixture_path))
        verdict_dict = verdict_to_dict(verdict)
        replay_results.append({"fixture": fixture_name, "verdict": verdict_dict})
        with (outputs / f"{fixture_path.stem}_verdict.json").open("w", encoding="utf-8") as handle:
            json.dump(verdict_dict, handle, indent=2)
        append_jsonl(audit_path, build_audit_event(verdict))

    summary = summarize_verdicts([item["verdict"] for item in replay_results])
    demo_output = {
        "replays": replay_results,
        "summary": summary,
        "audit_log": str(audit_path.relative_to(repo_root())).replace("\\", "/"),
    }
    with (outputs / "demo_output.json").open("w", encoding="utf-8") as handle:
        json.dump(demo_output, handle, indent=2)
    return demo_output


if __name__ == "__main__":
    print(json.dumps(run_demo(), indent=2))
