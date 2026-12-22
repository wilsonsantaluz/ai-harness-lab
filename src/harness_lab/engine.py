"""Experimental prompt treatment and bounded feedback loop."""
import hashlib
import time

from .models import Attempt, Mode, RunResult
from .providers import Provider
from .sandbox import extract_code, validate
from .tasks import Task

CONTEXT = (
    "Engineering conventions: implement only the requested function; use Python 3.12 "
    "stdlib; keep the function pure and deterministic; do not modify global state, "
    "read files, use networking, or invoke subprocesses. Return only Python source code. "
    "Preserve the specified function name and handle documented edge cases."
)


def messages_for(task: Task, mode: Mode) -> list[dict[str, str]]:
    system = "You write Python functions. Reply with Python source code only."
    if mode != "baseline":
        system += " " + CONTEXT
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": f"TASK_ID: {task.name}\n{task.spec}\nSignature: {task.signature}"},
    ]


def run(task: Task, mode: Mode, provider: Provider) -> RunResult:
    started = time.monotonic()
    messages = messages_for(task, mode)
    attempts: list[Attempt] = []
    error = None
    for index in range(1, 4 if mode == "harness" else 2):
        try:
            generation = provider.generate(messages)
            source = extract_code(generation.content)
            evaluation = validate(source, task)
            attempts.append(Attempt(
                index=index,
                source_sha256=hashlib.sha256(source.encode("utf-8")).hexdigest(),
                validation=evaluation,
                prompt_tokens=generation.prompt_tokens,
                completion_tokens=generation.completion_tokens,
            ))
            if evaluation.passed:
                break
            if mode == "harness" and index < 3:
                messages.append({"role": "assistant", "content": source})
                messages.append({
                    "role": "user",
                    "content": "TEST FAILURE FEEDBACK:\n" + evaluation.test_output[-2500:]
                    + "\nRepair your implementation. Return complete Python source only.",
                })
        except (RuntimeError, ValueError, OSError, KeyError, TypeError) as exc:
            error = f"{type(exc).__name__}: {exc}"
            break
    return RunResult(
        task=task.name, mode=mode, provider=provider.name, model=provider.model,
        success=bool(attempts and attempts[-1].validation.passed),
        attempts=attempts, elapsed_seconds=time.monotonic()-started, error=error,
    )
