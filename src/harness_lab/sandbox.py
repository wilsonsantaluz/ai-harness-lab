"""Docker-only execution. Never run untrusted generated source on the host."""
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from .models import Validation
from .tasks import Task


def extract_code(response: str) -> str:
    text = response.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if len(lines) >= 3 and lines[-1].strip() == "```":
            text = "\n".join(lines[1:-1])
    if len(text.encode("utf-8")) > 32_000:
        raise ValueError("Generated response exceeds 32 KB")
    return text + "\n"


def validate(source: str, task: Task) -> Validation:
    """Run stdlib assertion tests in a restricted, ephemeral Docker container."""
    if not shutil.which("docker"):
        raise RuntimeError("Docker is required; host execution is disabled")
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="harness-") as folder:
        location = Path(folder)
        (location / "solution.py").write_text(source, encoding="utf-8")
        (location / "test_solution.py").write_text(task.tests, encoding="utf-8")
        runner = """import runpy
import sys
import traceback
sys.path.insert(0, '/work')
try:
    scope = runpy.run_path('/work/test_solution.py')
    tests = [(name, fn) for name, fn in scope.items()
             if name.startswith('test_') and callable(fn)]
    passed = 0
    for name, fn in tests:
        try:
            fn()
            passed += 1
            print(name + ': PASS', flush=True)
        except BaseException:
            print(name + ': FAIL', flush=True)
            traceback.print_exc()
    print(f'HARNESS_COUNTS={passed}/{len(tests)}', flush=True)
    sys.exit(0 if tests and passed == len(tests) else 1)
except BaseException:
    traceback.print_exc()
    sys.exit(1)
"""
        (location / "runner.py").write_text(runner, encoding="utf-8")
        command = [
            "docker", "run", "--rm", "--network", "none",
            "--read-only", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "--pids-limit", "64", "--memory", "256m", "--cpus", "1",
            "--user", "65534:65534", "--tmpfs", "/tmp:rw,noexec,nosuid,size=32m",
            "--env", "PYTHONDONTWRITEBYTECODE=1",
            "--mount", f"type=bind,src={location.resolve()},dst=/work,readonly",
            "--workdir", "/work", "python:3.12-slim",
            "python", "/work/runner.py",
        ]
        try:
            proc = subprocess.run(command, capture_output=True, text=True, timeout=25, check=False)
        except subprocess.TimeoutExpired:
            return Validation(passed=False, test_output="Container timed out",
                              duration_seconds=time.monotonic()-started)
        combined = (proc.stdout + "\n" + proc.stderr)[-5000:]
        marker = re.search(r"^HARNESS_COUNTS=(\d+)/(\d+)$", proc.stdout, re.MULTILINE)
        passed_count, total = (int(marker[1]), int(marker[2])) if marker else (0, 0)
        return Validation(
            passed=proc.returncode == 0 and total > 0 and passed_count == total,
            tests_passed=passed_count,
            tests_total=total,
            test_output=combined,
            duration_seconds=time.monotonic()-started,
        )
