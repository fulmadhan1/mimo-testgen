"""Tests for the analyzer module."""

import pytest
from pathlib import Path

from mimo_testgen.analyzer import (
    get_defined_functions,
    get_tested_functions,
    analyze_test_quality,
    analyze,
)


class TestGetDefinedFunctions:
    """Tests for extracting defined functions from source."""

    def test_finds_public_functions(self):
        code = "def public_func(): pass\ndef _private(): pass"
        result = get_defined_functions(code)
        assert "public_func" in result
        assert "_private" not in result

    def test_finds_classes(self):
        code = "class MyClass:\n    def method(self): pass"
        result = get_defined_functions(code)
        assert "MyClass" in result

    def test_handles_syntax_error(self):
        code = "def broken("
        result = get_defined_functions(code)
        assert result == []


class TestGetTestedFunctions:
    """Tests for extracting tested function references."""

    def test_finds_called_functions(self):
        code = "def test_one():\n    result = add(1, 2)\n    assert result == 3"
        result = get_tested_functions(code)
        assert "add" in result

    def test_finds_method_calls(self):
        code = "def test_it():\n    calc.compute('add', 1, 2)"
        result = get_tested_functions(code)
        assert "compute" in result


class TestAnalyzeTestQuality:
    """Tests for test quality scoring."""

    def test_high_quality_tests(self, sample_test_code):
        """Well-written tests should score high."""
        result = analyze_test_quality(sample_test_code)
        assert result["score"] >= 60
        assert result["num_tests"] >= 5

    def test_no_tests_scores_low(self):
        """No test functions should score poorly."""
        result = analyze_test_quality("# no tests here\nx = 1")
        assert result["score"] < 60

    def test_syntax_error_scores_zero(self):
        """Broken syntax should score zero."""
        result = analyze_test_quality("def test_broken(")
        assert result["score"] == 0
        assert len(result["suggestions"]) > 0

    def test_detects_parametrize(self, sample_test_code):
        """Should recognize parametrize usage as a strength."""
        result = analyze_test_quality(sample_test_code)
        strength_text = " ".join(result.get("strengths", []))
        assert "parametrize" in strength_text.lower()


class TestAnalyze:
    """Integration tests for the full analyze function."""

    def test_full_analysis(self, sample_source, tmp_path):
        """Test full analysis pipeline on real files."""
        test_code = '''import pytest
from calculator import add, subtract, divide

def test_add():
    assert add(1, 2) == 3

def test_subtract():
    assert subtract(5, 3) == 2

def test_divide():
    assert divide(10, 2) == 5.0
'''
        test_path = tmp_path / "test_calculator.py"
        test_path.write_text(test_code)

        report = analyze(sample_source, test_path, run_tests=False)

        assert report.test_count == 3
        assert "add" in report.covered_functions
        assert "subtract" in report.covered_functions
        assert report.quality_score > 0

    def test_analysis_with_no_tests(self, sample_source, tmp_path):
        """Analysis with empty test file."""
        test_path = tmp_path / "test_empty.py"
        test_path.write_text("# no real tests\n")

        report = analyze(sample_source, test_path, run_tests=False)

        assert report.test_count == 0
        assert len(report.uncovered_functions) > 0
