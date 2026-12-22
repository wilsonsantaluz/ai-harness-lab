"""Small fixed coding tasks and tests, kept outside the LLM prompt."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Task:
    name: str
    spec: str
    signature: str
    tests: str


TASKS: dict[str, Task] = {
    "sum_even": Task(
        "sum_even",
        "Implement sum_even(values): return the sum of even integers in the iterable. "
        "The input may be empty. Negative even integers count. Reject booleans.",
        "def sum_even(values):",
        """from solution import sum_even
def test_empty():
    assert sum_even([]) == 0
def test_mixed():
    assert sum_even([1, 2, -4, 5, 8]) == 6
def test_boolean():
    assert sum_even([True, 2]) == 2
""",
    ),
    "normalize_name": Task(
        "normalize_name",
        "Implement normalize_name(value): collapse whitespace, trim ends, and title-case "
        "each word. An empty or whitespace-only string yields an empty string.",
        "def normalize_name(value):",
        """from solution import normalize_name
def test_spaces():
    assert normalize_name("  ada   LOVELACE ") == "Ada Lovelace"
def test_empty():
    assert normalize_name("   ") == ""
def test_tabs():
    assert normalize_name("grace\\t hopper") == "Grace Hopper"
""",
    ),
    "unique_sorted": Task(
        "unique_sorted",
        "Implement unique_sorted(values): return a new ascending list of unique integers. "
        "Do not mutate the input. Reject booleans as integers.",
        "def unique_sorted(values):",
        """from solution import unique_sorted
def test_order():
    assert unique_sorted([4, 1, 4, -2]) == [-2, 1, 4]
def test_empty():
    assert unique_sorted([]) == []
def test_bool():
    assert unique_sorted([True, 1, 2]) == [1, 2]
""",
    ),
}
