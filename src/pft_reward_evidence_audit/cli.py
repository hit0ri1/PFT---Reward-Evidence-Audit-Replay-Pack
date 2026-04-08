"""CLI for the reward evidence audit replay pack."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .audit import append_jsonl
from .demo_runner import outputs_dir, run_demo, summarize_verdicts
from .evaluator import build_audit_event, evaluate, load_fixture, verdict_to_dict


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="pft-reward-audit")
    subparsers = parser.add_subparsers(dest="command", required=True)

    evaluate_parser = subparsers.add_parser("evaluate", help="Evaluate one fixture.")
    evaluate_parser.add_argument("fixture", type=Path)
    evaluate_parser.add_argument("--audit-log", type=Path)

    subparsers.add_parser("demo", help="Run all bundled fixtures.")
    subparsers.add_parser("summary", help="Summarize bundled demo outputs.")
    return parser


def main() -> int:
    args = build_parser().parse_args()

    if args.command == "evaluate":
        verdict = evaluate(load_fixture(args.fixture))
        verdict_dict = verdict_to_dict(verdict)
        if args.audit_log:
            append_jsonl(args.audit_log, build_audit_event(verdict))
        print(json.dumps(verdict_dict, indent=2))
        return 0

    if args.command == "demo":
        print(json.dumps(run_demo(), indent=2))
        return 0

    if args.command == "summary":
        demo_output_path = outputs_dir() / "demo_output.json"
        with demo_output_path.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)
        summary = summarize_verdicts([item["verdict"] for item in payload["replays"]])
        print(json.dumps(summary, indent=2))
        return 0

    raise RuntimeError(f"Unhandled command: {args.command}")


if __name__ == "__main__":
    raise SystemExit(main())
