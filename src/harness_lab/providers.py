"""Generation providers. No evaluation code is sent to the model."""
import os
from typing import Protocol

import httpx

from .models import Generation


class Provider(Protocol):
    name: str
    model: str

    def generate(self, messages: list[dict[str, str]]) -> Generation: ...


CORRECT = {
    "sum_even": "def sum_even(values):\n    return sum(v for v in values if type(v) is int and v % 2 == 0)\n",
    "normalize_name": "def normalize_name(value):\n    return ' '.join(value.split()).title()\n",
    "unique_sorted": "def unique_sorted(values):\n    return sorted({v for v in values if type(v) is int})\n",
}


class FixtureProvider:
    """Smoke-test the feedback loop; results must not be presented as LLM evidence."""

    name = "fixture"
    model = "deterministic-fixture"

    def generate(self, messages: list[dict[str, str]]) -> Generation:
        prompt = "\n".join(m["content"] for m in messages)
        task = next((key for key in CORRECT if f"TASK_ID: {key}" in prompt), None)
        if task is None:
            raise ValueError("Unknown fixture task")
        if "TEST FAILURE FEEDBACK:" in prompt:
            return Generation(content=CORRECT[task])
        return Generation(content="def " + {
            "sum_even": "sum_even(values):\n    return 0\n",
            "normalize_name": "normalize_name(value):\n    return value\n",
            "unique_sorted": "unique_sorted(values):\n    return list(values)\n",
        }[task])


class OpenAICompatibleProvider:
    name = "openai-compatible"

    def __init__(self) -> None:
        self.model = os.environ.get("HARNESS_MODEL", "")
        self.base_url = os.environ.get("HARNESS_BASE_URL", "").rstrip("/")
        self.api_key = os.environ.get("HARNESS_API_KEY", "")
        if not self.model or not self.base_url or not self.api_key:
            raise ValueError("Set HARNESS_MODEL, HARNESS_BASE_URL, HARNESS_API_KEY")
        if not self.base_url.startswith("https://"):
            raise ValueError("HARNESS_BASE_URL must use HTTPS")

    def generate(self, messages: list[dict[str, str]]) -> Generation:
        with httpx.Client(timeout=60, follow_redirects=False) as client:
            response = client.post(
                self.base_url + "/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={"model": self.model, "messages": messages, "temperature": 0},
            )
            response.raise_for_status()
            data = response.json()
        usage = data.get("usage") or {}
        return Generation(
            content=data["choices"][0]["message"]["content"] or "",
            prompt_tokens=usage.get("prompt_tokens"),
            completion_tokens=usage.get("completion_tokens"),
        )
