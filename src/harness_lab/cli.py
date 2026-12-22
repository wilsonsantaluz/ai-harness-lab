"""Command-line interface."""
import argparse
import json
import uuid
from pathlib import Path

from .engine import run
from .providers import FixtureProvider, OpenAICompatibleProvider
from .reports import summarize
from .tasks import TASKS


MODES = ("baseline", "context", "harness")


def _provider(name: str):
    return FixtureProvider() if name == "fixture" else OpenAICompatibleProvider()


def _persist(result, directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / f"{uuid.uuid4().hex}.json").write_text(
        result.model_dump_json(indent=2), encoding="utf-8"
    )


def main() -> None:
    parser = argparse.ArgumentParser(prog="harness-lab")
    parser.add_argument("--output", type=Path, default=Path("runs"))
    sub = parser.add_subparsers(dest="command", required=True)
    single = sub.add_parser("run")
    single.add_argument("--task", choices=TASKS, required=True)
    single.add_argument("--mode", choices=MODES, required=True)
    single.add_argument("--provider", choices=("fixture", "openai-compatible"), default="fixture")
    bench = sub.add_parser("benchmark")
    bench.add_argument("--provider", choices=("fixture", "openai-compatible"), default="fixture")
    bench.add_argument("--repetitions", type=int, default=3)
    sub.add_parser("report")
    args = parser.parse_args()

    if args.command == "report":
        print(json.dumps(summarize(args.output), indent=2))
        return
    provider = _provider(args.provider)
    if args.command == "run":
        result = run(TASKS[args.task], args.mode, provider)
        _persist(result, args.output)
        print(result.model_dump_json(indent=2))
    else:
        if not 1 <= args.repetitions <= 20:
            parser.error("--repetitions must be 1..20")
        for _ in range(args.repetitions):
            for task in TASKS.values():
                for mode in MODES:
                    result = run(task, mode, provider)
                    _persist(result, args.output)
                    print(f"{result.task} {mode}: {'PASS' if result.success else 'FAIL'} "
                          f"({len(result.attempts)} attempts)")
        print(json.dumps(summarize(args.output), indent=2))


if __name__ == "__main__":
    main()
