"""Test coverage analysis and quality scoring."""

import ast
import subprocess
import sys
import json
import tempfile
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional

from rich.console import Console
from rich.table import Table

console = Console()


@dataclass
class CoverageReport:
    """Coverage analysis results."""
    source_file: str
    test_file: str
    line_coverage: float = 0.0
    branch_coverage: float = 0.0
    missing_lines: list[int] = field(default_factory=list)
    covered_functions: list[str] = field(default_factory=list)
    uncovered_functions: list[str] = field(default_factory=list)
    test_count: int = 0
    quality_score: float = 0.0
    suggestions: list[str] = field(default_factory=list)


def get_defined_functions(source_code: str) -> list[str]:
    """Extract all public function and method names from source code."""
    try:
        tree = ast.parse(source_code)
    except SyntaxError:
        return []

    functions = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if not node.name.startswith("_"):
                functions.append(node.name)
        elif isinstance(node, ast.ClassDef):
            if not node.name.startswith("_"):
                functions.append(node.name)
    return functions


def get_tested_functions(test_code: str) -> list[str]:
    """Extract function names referenced in test code."""
    try:
        tree = ast.parse(test_code)
    except SyntaxError:
        return []

    tested = set()
    for node in ast.walk(tree):
        # Look for function calls and attribute access
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                tested.add(node.func.id)
            elif isinstance(node.func, ast.Attribute):
                tested.add(node.func.attr)
        elif isinstance(node, ast.Attribute):
            tested.add(node.attr)

    return sorted(tested)


def analyze_test_quality(test_code: str) -> dict:
    """Analyze test quality heuristically without running them."""
    try:
        tree = ast.parse(test_code)
    except SyntaxError as e:
        return {"score": 0, "suggestions": [f"Syntax error in tests: {e}"]}

    score = 50  # baseline
    suggestions = []
    strengths = []

    test_funcs = [
        n for n in ast.walk(tree)
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
        and n.name.startswith("test_")
    ]

    # Number of tests
    num_tests = len(test_funcs)
    if num_tests >= 5:
        score += 10
        strengths.append(f"Good number of tests ({num_tests})")
    elif num_tests < 3:
        suggestions.append("Add more tests for better coverage")

    # Check for assertions in each test
    tests_without_assert = 0
    for func in test_funcs:
        has_assert = False
        for node in ast.walk(func):
            if isinstance(node, ast.Assert):
                has_assert = True
                break
            if isinstance(node, ast.Call):
                func_name = ""
                if isinstance(node.func, ast.Name):
                    func_name = node.func.id
                elif isinstance(node.func, ast.Attribute):
                    func_name = node.func.attr
                if "assert" in func_name.lower() or func_name in ("raises", "warns"):
                    has_assert = True
                    break
        if not has_assert:
            tests_without_assert += 1

    if tests_without_assert == 0:
        score += 15
        strengths.append("All tests contain assertions")
    else:
        score -= tests_without_assert * 5
        suggestions.append(f"{tests_without_assert} test(s) lack assertions")

    # Check for parametrize usage
    source = ast.dump(tree)
    if "parametrize" in test_code:
        score += 10
        strengths.append("Uses parametrize for data-driven tests")

    # Check for fixtures
    if "fixture" in test_code or "@pytest.fixture" in test_code:
        score += 5
        strengths.append("Uses fixtures for test setup")

    # Check for exception testing
    if "raises" in test_code:
        score += 10
        strengths.append("Tests exception handling")

    # Check for mocks
    if "mock" in test_code.lower() or "Mock" in test_code:
        score += 5
        strengths.append("Uses mocking for isolation")

    # Check for docstrings
    docs = sum(1 for f in test_funcs if ast.get_docstring(f))
    if docs >= num_tests * 0.5:
        score += 5
        strengths.append("Tests have docstrings")

    score = max(0, min(100, score))

    return {
        "score": score,
        "num_tests": num_tests,
        "strengths": strengths,
        "suggestions": suggestions,
    }


def run_coverage(
    source_path: str | Path,
    test_path: str | Path,
) -> tuple[float, list[int]]:
    """Run pytest --cov and return coverage percentage + missing lines."""
    source_path = Path(source_path).resolve()
    test_path = Path(test_path).resolve()

    try:
        result = subprocess.run(
            [
                sys.executable, "-m", "pytest",
                str(test_path),
                f"--cov={source_path.stem}",
                f"--cov-report=json:{tempfile.mktemp(suffix='.json')}",
                "--no-header", "-q",
            ],
            capture_output=True,
            text=True,
            timeout=60,
            cwd=str(source_path.parent),
        )
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return 0.0, []

    # Try to parse coverage JSON
    cov_files = list(Path(tempfile.gettempdir()).glob("*.json"))
    for f in cov_files:
        try:
            data = json.loads(f.read_text())
            if "files" in data:
                for fname, info in data["files"].items():
                    if source_path.name in fname:
                        summary = info.get("summary", {})
                        lines = summary.get("percent_covered", 0)
                        missing = info.get("missing_lines", [])
                        return lines, missing
        except (json.JSONDecodeError, KeyError):
            continue

    return 0.0, []


def analyze(
    source_path: str | Path,
    test_path: str | Path,
    run_tests: bool = False,
) -> CoverageReport:
    """Full analysis of test quality and coverage."""
    source_path = Path(source_path)
    test_path = Path(test_path)

    source_code = source_path.read_text(encoding="utf-8")
    test_code = test_path.read_text(encoding="utf-8")

    defined = get_defined_functions(source_code)
    referenced = get_tested_functions(test_code)

    covered = [f for f in defined if f in referenced]
    uncovered = [f for f in defined if f not in referenced]

    quality = analyze_test_quality(test_code)

    line_cov = 0.0
    missing_lines = []
    if run_tests:
        line_cov, missing_lines = run_coverage(source_path, test_path)

    report = CoverageReport(
        source_file=str(source_path),
        test_file=str(test_path),
        line_coverage=line_cov,
        missing_lines=missing_lines,
        covered_functions=covered,
        uncovered_functions=uncovered,
        test_count=quality.get("num_tests", 0),
        quality_score=quality["score"],
        suggestions=quality["suggestions"],
    )

    return report


def print_report(report: CoverageReport) -> None:
    """Pretty-print a coverage report using rich."""
    table = Table(title="Test Analysis Report", show_lines=True)
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="green")

    table.add_row("Source File", report.source_file)
    table.add_row("Test File", report.test_file)
    table.add_row("Test Count", str(report.test_count))
    table.add_row("Quality Score", f"{report.quality_score}/100")

    if report.line_coverage > 0:
        table.add_row("Line Coverage", f"{report.line_coverage:.1f}%")

    table.add_row("Functions Covered", ", ".join(report.covered_functions) or "none")
    table.add_row("Functions Uncovered", ", ".join(report.uncovered_functions) or "none")

    if report.suggestions:
        table.add_row("Suggestions", "\n".join(f"• {s}" for s in report.suggestions))

    console.print(table)
