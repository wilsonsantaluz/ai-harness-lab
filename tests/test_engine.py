from harness_lab.engine import messages_for
from harness_lab.providers import FixtureProvider
from harness_lab.tasks import TASKS


def test_baseline_omits_context():
    messages = messages_for(TASKS["sum_even"], "baseline")
    assert "Engineering conventions:" not in messages[0]["content"]


def test_context_adds_rules():
    messages = messages_for(TASKS["sum_even"], "context")
    assert "pure and deterministic" in messages[0]["content"]


def test_fixture_repairs_after_feedback():
    provider = FixtureProvider()
    messages = messages_for(TASKS["sum_even"], "harness")
    bad = provider.generate(messages)
    messages.append({"role": "user", "content": "TEST FAILURE FEEDBACK: failed"})
    fixed = provider.generate(messages)
    assert bad.content != fixed.content
    assert "type(v) is int" in fixed.content
