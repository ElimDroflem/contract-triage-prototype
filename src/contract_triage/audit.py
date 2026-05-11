"""Audit log: append one structured record per decision to a JSONL file.

JSONL = one JSON object per line. Reader is defensive: malformed lines
are skipped (with a count returned alongside the records) rather than
crashing the caller.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

AUDIT_LOG_PATH = Path(__file__).resolve().parents[2] / "audit_log.jsonl"


def log_decision(record):
    """Append one record to the audit log, with a UTC timestamp."""
    enriched = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        **record,
    }
    with open(AUDIT_LOG_PATH, "a") as f:
        f.write(json.dumps(enriched) + "\n")


def read_log(limit=None):
    """Read records from the audit log, skipping malformed lines.

    Returns (records, skipped_count). Skipped lines are non-blank lines
    that failed to parse as JSON. Blank lines are silently ignored.
    """
    if not AUDIT_LOG_PATH.exists():
        return [], 0
    records = []
    skipped = 0
    with open(AUDIT_LOG_PATH) as f:
        for line in f:
            stripped = line.strip()
            if not stripped:
                continue
            try:
                records.append(json.loads(stripped))
            except json.JSONDecodeError:
                skipped += 1
                continue
    if limit:
        records = records[-limit:]
    return records, skipped


def dump_pretty(head=3):
    """Pretty-print the first N records from the audit log."""
    records, skipped = read_log()
    if skipped:
        print(f"[note: {skipped} malformed lines in log were skipped]", file=sys.stderr)
    for r in records[:head]:
        print(json.dumps(r, indent=2))
        print()


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--head":
        dump_pretty(head=int(sys.argv[2]))
    elif len(sys.argv) >= 2 and sys.argv[1] == "--head":
        dump_pretty(head=3)
    else:
        # Smoke test: write a fake record, then read it back.
        log_decision({
            "contract": "smoke_test.txt",
            "clause_number": 1,
            "clause_type": "auto_renewal",
            "confidence": "medium",
            "decision": "propose_redline",
            "based_on": "auto-renewal-001",
            "match_score": 0.78,
        })
        records, skipped = read_log(limit=3)
        print(f"Last {len(records)} entries (skipped {skipped} malformed):")
        for r in records:
            print(json.dumps(r, indent=2))
