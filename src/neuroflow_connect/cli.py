"""Command-line demonstration for the NeuroFlow Connect workflow."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Sequence

from .workflow import apply_human_review, process_referral


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Process a synthetic EEG referral through a human-review workflow."
    )
    parser.add_argument("referral", type=Path, help="Path to a synthetic referral JSON file")
    parser.add_argument(
        "--decision",
        choices=("approve", "edit", "reject", "escalate"),
        help="Optional human-review decision",
    )
    parser.add_argument("--reviewer", help="Demo reviewer identifier")
    parser.add_argument("--note", help="Required human-review note")
    parser.add_argument(
        "--audit-log",
        type=Path,
        default=Path("audit.jsonl"),
        help="Redacted audit-event destination",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    with args.referral.open("r", encoding="utf-8") as stream:
        referral = json.load(stream)

    package = process_referral(referral)

    if args.decision:
        if not args.reviewer or not args.note:
            raise SystemExit("--reviewer and --note are required with --decision")
        package, audit_event = apply_human_review(
            package,
            decision=args.decision,
            reviewer=args.reviewer,
            note=args.note,
        )
        with args.audit_log.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(audit_event, sort_keys=True) + "\n")

    print(json.dumps(package, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

