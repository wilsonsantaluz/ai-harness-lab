from harness_lab.models import Attempt, RunResult, Validation
from harness_lab.reports import summarize


def test_report(tmp_path):
    result = RunResult(task="sum_even", mode="baseline", provider="fixture",
                       model="fixture", success=False, elapsed_seconds=1.5,
                       attempts=[Attempt(index=1, source_sha256="abc",
                                         validation=Validation(passed=False))])
    (tmp_path / "sample.json").write_text(result.model_dump_json())
    rows = summarize(tmp_path)
    assert rows[0]["pass_rate"] == 0
    assert rows[0]["mean_attempts"] == 1
