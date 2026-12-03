"""Score the triage agent against the answer key in data/tickets.json.

Usage (from anywhere):
    backend/venv/bin/python backend/evaluate.py [--limit N] [--label NAME]

Calls triage_ticket() directly and never touches the database, so running an
evaluation can't change ticket statuses or saved predictions.
"""
import argparse
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

import triage

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
TICKETS_FILE = DATA_DIR / "tickets.json"


def runbook_modules(runbook: str) -> dict:
    """Map each runbook ID to its module, e.g. {"RB-01": "Basis"}."""
    pattern = r"^##\s+(RB-\d+).*?\nModule:\s*([^|\n]+)"
    return {rb: mod.strip() for rb, mod in re.findall(pattern, runbook, flags=re.MULTILINE)}


def score(correct: int, total: int) -> dict:
    # rate is null when nothing was tested (e.g. --limit skipped all tricky tickets).
    rate = round(correct / total, 3) if total else None
    return {"correct": correct, "total": total, "rate": rate}


def fmt(metric: dict) -> str:
    if metric["rate"] is None:
        return "n/a (0 tickets)"
    return f"{metric['rate'] * 100:5.1f}%  ({metric['correct']}/{metric['total']})"


def report_path(label: Optional[str]) -> Path:
    if not label:
        return DATA_DIR / "eval_report.json"
    # Allow only safe characters so a label can't create odd file paths.
    if not re.fullmatch(r"[A-Za-z0-9_-]+", label):
        sys.exit("--label may only contain letters, digits, '-' and '_'")
    return DATA_DIR / f"eval_report_{label}.json"


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate the triage agent.")
    parser.add_argument("--limit", type=int, help="only evaluate the first N tickets")
    parser.add_argument("--label", help="save as data/eval_report_<label>.json")
    args = parser.parse_args()
    out_path = report_path(args.label)  # Validate the label before spending minutes on the model.

    tickets = json.loads(TICKETS_FILE.read_text())
    if args.limit is not None:
        tickets = tickets[: args.limit]
    modules = runbook_modules(triage.load_runbook())

    results = []
    started = time.time()
    for i, t in enumerate(tickets, start=1):
        t0 = time.time()
        try:
            # Only title and description go to the agent; expected_* is the answer key.
            r = triage.triage_ticket(t["title"], t["description"])
        except triage.OllamaUnavailable as e:
            sys.exit(f"\nStopped at ticket {t['id']}: {e}\nNo report written.")

        row = {
            "id": t["id"],
            "title": t["title"],
            "expected_runbook": t["expected_runbook"],
            "predicted_runbook": r.runbook_id,
            "expected_level": t["expected_level"],
            "predicted_level": r.level,
            "expected_module": t["expected_module"],
            "predicted_module": modules.get(r.runbook_id) if r.runbook_id else None,
            "confidence": r.confidence,
            "status": r.status,
            # Why the agent decided what it did, to make wrong answers easy to diagnose.
            "matched_symptom": r.matched_symptom,
            "out_of_scope_reason": r.out_of_scope_reason,
            "verifier_reason": r.verifier_reason,
        }
        row["runbook_ok"] = row["predicted_runbook"] == row["expected_runbook"]
        row["level_ok"] = row["predicted_level"] == row["expected_level"]
        results.append(row)

        verdict = "ok" if row["runbook_ok"] and row["level_ok"] else (
            f"WRONG expected={row['expected_runbook']}/{row['expected_level']} "
            f"got={row['predicted_runbook']}/{row['predicted_level']} conf={r.confidence}"
        )
        print(f"[{i}/{len(tickets)}] {t['id']} {verdict} ({time.time() - t0:.1f}s)", flush=True)

    normal = [r for r in results if r["expected_runbook"] is not None]
    should_escalate = [r for r in results if r["expected_runbook"] is None]

    metrics = {
        "runbook_accuracy": score(sum(r["runbook_ok"] for r in results), len(results)),
        "normal_accuracy": score(sum(r["runbook_ok"] for r in normal), len(normal)),
        "escalation_recall": score(
            sum(r["status"] == "escalated" for r in should_escalate), len(should_escalate)
        ),
        "false_match_rate": score(
            sum(r["predicted_runbook"] is not None for r in should_escalate), len(should_escalate)
        ),
        "level_accuracy": score(sum(r["level_ok"] for r in results), len(results)),
        # Normal tickets only: on tricky tickets expected_module is just a best guess.
        "module_accuracy": score(
            sum(r["predicted_module"] == r["expected_module"] for r in normal), len(normal)
        ),
    }

    keep = ("id", "title", "expected_runbook", "predicted_runbook", "expected_level",
            "predicted_level", "expected_module", "predicted_module", "confidence", "status",
            "matched_symptom", "out_of_scope_reason", "verifier_reason")
    wrong = [{k: r[k] for k in keep} for r in results if not (r["runbook_ok"] and r["level_ok"])]

    report = {
        "run_at": datetime.now().isoformat(timespec="seconds"),
        "model": triage.MODEL,
        "confidence_threshold": triage.CONFIDENCE_THRESHOLD,
        "label": args.label,
        "limit": args.limit,
        "tickets_evaluated": len(results),
        "normal_tickets": len(normal),
        "should_escalate_tickets": len(should_escalate),
        "duration_seconds": round(time.time() - started, 1),
        "metrics": metrics,
        "wrong": wrong,
    }
    out_path.write_text(json.dumps(report, indent=2) + "\n")

    print(f"\nModel {triage.MODEL}, {len(results)} tickets "
          f"({len(normal)} normal, {len(should_escalate)} should escalate)")
    for name, m in metrics.items():
        print(f"  {name:<18} {fmt(m)}")
    print(f"\nWrong tickets: {len(wrong)}")
    for w in wrong:
        print(f"  {w['id']}  runbook {w['expected_runbook']} -> {w['predicted_runbook']}, "
              f"level {w['expected_level']} -> {w['predicted_level']}, conf {w['confidence']}")
    print(f"\nSaved {out_path}")


if __name__ == "__main__":
    main()
