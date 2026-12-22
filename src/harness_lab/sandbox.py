"""Docker-only execution. Do not run untrusted code on the host."""
import json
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
    """Runs pytest in disposable Docker; requires a trusted Docker daemon."""
    if not shutil.which("docker"):
        raise RuntimeError("Docker is required; host execution is disabled")
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="harness-") as folder:
        location = Path(folder)
        (location / "solution.py").write_text(source, encoding="utf-8")
        (location / "test_solution.py").write_text(task.tests, encoding="utf-8")
        # The container never sees a provider key or user home directory.
        script = (
            "import json,pytest;"
            "status=pytest.main(['-q','-p','no:cacheprovider','/work/test_solution.py']);"
            "print('HARNESS_EXIT='+str(int(status)))"
        )
        command = [
            "docker", "run", "--rm", "--network", "none",
            "--read-only", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "--pids-limit", "64", "--memory", "256m", "--cpus", "1",
            "--user", "65534:65534", "--tmpfs", "/tmp:rw,noexec,nosuid,size=32m",
            "--env", "PYTHONDONTWRITEBYTECODE=1",
            "--mount", f"type=bind,src={location.resolve()},dst=/work,readonly",
            "--workdir", "/work", "python:3.12-slim",
            "python", "-c", script,
        ]
        # pytest is not installed in the Python base image: bundle a self-contained
        # stdlib-only test runner inside the container instead.
        command[-2:] = ["python", "-c"]
        command.append(
            "import runpy,sys,traceback; "
            "sys.path.insert(0,'/work'); "
            "ns=runpy.run_path('/work/test_solution.py'); "
            "tests=[(k,v) for k,v in ns.items() if k.startswith('test_') and callable(v)]; "
            "failures=0; "
            "exec('for name,fn in tests:\\n"
            " try: fn(); print(name+\": PASS\")\\n"
            " except Exception as exc: failures+=1; print(name+\": FAIL \"+repr(exc))'); "
            "print('HARNESS_COUNTS='+str(len(tests)-failures)+'/'+str(len(tests))); "
            "sys.exit(0 if tests and not failures else 1)"
        )
        try:
            proc = subprocess.run(command, capture_output=True, text=True, timeout=25, check=False)
        except subprocess.TimeoutExpired:
            return Validation(passed=False, test_output="Container timed out", duration_seconds=time.monotonic()-started)
        combined = (proc.stdout + "\n" + proc.stderr)[-5000:]
        marker = next((line for line in proc.stdout.splitlines() if line.startswith("HARNESS_COUNTS=")), "")
        counts = marker.removeprefix("HARNESS_COUNTS=").split("/")
        passed_count, total = (int(counts[0]), int(counts[1])) if len(counts) == 2 else (0, 0)
        return Validation(
            passed=proc.returncode == 0 and total > 0 and passed_count == total,
            tests_passed=passed_count,
            tests_total=total,
            test_output=combined,
            duration_seconds=time.monotonic()-started,
        )
