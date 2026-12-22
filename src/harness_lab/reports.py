"""Read and summarize run artifacts."""
import json
from collections import defaultdict
from pathlib import Path

from .models import RunResult


def summarize(directory: Path) -> list[dict]:
    grouped: dict[str, list[RunResult]] = defaultdict(list)
    for file in sorted(directory.glob("*.json")):
        record = RunResult.model_validate(json.loads(file.read_text(encoding="utf-8")))
        grouped[record.mode].append(record)
    rows = []
    for mode in ("baseline", "context", "harness"):
        runs = grouped[mode]
        if not runs:
            continue
        token_values = [
            a.prompt_tokens + a.completion_tokens
            for r in runs for a in r.attempts
            if a.prompt_tokens is not None and a.completion_tokens is not None
        ]
        rows.append({
            "mode": mode,
            "runs": len(runs),
            "pass_rate": round(sum(r.success for r in runs) / len(runs), 3),
            "mean_seconds": round(sum(r.elapsed_seconds for r in runs) / len(runs), 3),
            "mean_attempts": round(sum(len(r.attempts) for r in runs) / len(runs), 2),
            "tokens_reported": sum(token_values) if token_values else None,
            "errors": sum(r.error is not None for r in runs),
        })
    return rows
