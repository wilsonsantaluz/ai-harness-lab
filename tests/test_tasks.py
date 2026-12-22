from harness_lab.tasks import TASKS


def test_three_unique_tasks():
    assert len(TASKS) == 3
    assert all(task.tests.count("def test_") >= 3 for task in TASKS.values())
