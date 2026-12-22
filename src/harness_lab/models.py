"""Structured run records."""
from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field


Mode = Literal["baseline", "context", "harness"]


class Generation(BaseModel):
    content: str
    prompt_tokens: int | None = None
    completion_tokens: int | None = None


class Validation(BaseModel):
    passed: bool
    tests_passed: int = 0
    tests_total: int = 0
    test_output: str = ""
    lint_output: str = ""
    architecture_ok: bool = True
    duration_seconds: float = 0.0


class Attempt(BaseModel):
    index: int
    source_sha256: str
    validation: Validation
    prompt_tokens: int | None = None
    completion_tokens: int | None = None


class RunResult(BaseModel):
    task: str
    mode: Mode
    provider: str
    model: str
    success: bool
    attempts: list[Attempt] = Field(default_factory=list)
    elapsed_seconds: float
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    error: str | None = None
