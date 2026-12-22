# AI Harness Lab

A small, reproducible Python proof of concept for measuring whether context engineering, architectural constraints and automated feedback improve LLM-generated code.

**Status:** experimental MVP — not a production sandbox.

## The experiment

Run the same three Python programming tasks in three modes:

- **baseline:** task instructions only; one attempt and a final validation.
- **context:** adds explicit requirements, architectural boundaries and example conventions; one attempt.
- **harness:** the same contextual instructions plus automated test feedback and up to three attempts.

The task, model, temperature, test suite and scoring stay constant across modes. Repeated runs help reveal variability. Passing tests measure correctness, while lint/architecture violations, repair attempts, latency and token usage are reported separately. Never treat fabricated demo measurements as real evidence.

## Install

Python 3.12+:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
```

## Run locally (no API key)

```bash
harness-lab run --provider fixture --task sum_even --mode harness
harness-lab benchmark --provider fixture --repetitions 2
harness-lab report
```

The fixture provider is a **deterministic infrastructure smoke test**, not an AI benchmark. It deliberately produces an incorrect first attempt in harness mode to exercise the repair loop.

## Run with a real LLM

The OpenAI-compatible HTTP adapter works with gateways or providers implementing the Chat Completions API:

```bash
# Linux/macOS:
export HARNESS_API_KEY="..."
export HARNESS_BASE_URL="https://your-provider.example/v1"
export HARNESS_MODEL="your-model"
# Windows PowerShell: $env:HARNESS_API_KEY="..."; etc.
harness-lab benchmark --provider openai-compatible --repetitions 3
harness-lab report
```

Do not commit API credentials. The adapter defaults to a 60-second HTTP timeout; requests execute sequentially. Usage and price depend on the provider; **cost is not estimated** unless real billing data is separately available.

## Outputs

Runs are stored under `runs/` as JSON. `harness-lab report` aggregates pass rates, mean latency, token consumption when reported by the provider and retry counts per mode. Each run includes the original task, model, attempt count, validation evidence and generated-code hash.

## Safety boundary

Generated code is **untrusted**. The MVP executes tests only in an explicit Docker container, with no network, read-only root filesystem, constrained memory/CPU/PIDs, non-root user, dropped Linux capabilities and limited process time. Docker is required for all execution, including fixture mode. Neither Docker flags nor timeouts are a universal security boundary: use an isolated development machine or hardened VM, never mount secrets or host directories containing sensitive files, and do not use this tool to run unknown third-party code on production machines. No host subprocess fallback is provided.

## Design

```text
src/harness_lab/
  cli.py         CLI and benchmark orchestration
  engine.py      instruction variants and feedback loop
  providers.py   deterministic fixture and HTTP LLM adapter
  sandbox.py     guarded Docker-only test execution
  tasks.py       benchmark tasks and hidden tests
  models.py      typed metrics and artifacts
  reports.py     aggregate metrics
tests/           unit tests (no Docker required)
.github/workflows/ci.yml
```

## Interpreting results

Test pass rate alone can be gamed; record constraints, task completeness and retries. Compare the same model across three conditions and multiple repetitions. The fixture proves wiring only. The demo tasks are intentionally small and do not establish general claims about code quality.

## Roadmap

Expand task diversity, capture provider-reported billing, add pre-registered evaluation criteria, confidence intervals and cross-model experiments; consider a separate VM-backed worker for stronger isolation.

MIT License. © 2026 Wilson Luz.
