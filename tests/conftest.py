"""Shared fixtures for mimo-testgen tests."""

import pytest
from pathlib import Path

from mimo_testgen.config import Config


@pytest.fixture
def sample_config():
    """A test configuration with a dummy API key."""
    return Config(
        api_key="test-key-12345",
        api_base="https://api.test.example.com/v1",
        model="MiMo-V2.5-Pro",
        framework="pytest",
        max_tokens=2048,
        temperature=0.3,
    )


@pytest.fixture
def sample_source(tmp_path):
    """A sample Python source file for testing."""
    code = '''"""Sample calculator module."""


def add(a: int, b: int) -> int:
    """Add two numbers."""
    return a + b


def subtract(a: int, b: int) -> int:
    """Subtract b from a."""
    return a - b


def divide(a: float, b: float) -> float:
    """Divide a by b."""
    if b == 0:
        raise ValueError("Cannot divide by zero")
    return a / b


class Calculator:
    """A simple calculator class."""

    def __init__(self):
        self.history = []

    def compute(self, op: str, a: float, b: float) -> float:
        """Perform a computation."""
        ops = {"add": add, "sub": subtract, "div": divide}
        if op not in ops:
            raise ValueError(f"Unknown operation: {op}")
        result = ops[op](a, b)
        self.history.append((op, a, b, result))
        return result

    def clear_history(self):
        """Clear computation history."""
        self.history.clear()
'''
    path = tmp_path / "calculator.py"
    path.write_text(code)
    return path


@pytest.fixture
def sample_test_code():
    """Sample test code for analysis testing."""
    return '''"""Tests for calculator module."""

import pytest
from calculator import add, subtract, divide, Calculator


class TestAdd:
    """Tests for the add function."""

    def test_add_positive_numbers(self):
        """Test adding positive numbers."""
        assert add(2, 3) == 5

    def test_add_negative_numbers(self):
        """Test adding negative numbers."""
        assert add(-1, -1) == -2

    @pytest.mark.parametrize("a,b,expected", [
        (0, 0, 0),
        (1, 0, 1),
        (-1, 1, 0),
    ])
    def test_add_parametrized(self, a, b, expected):
        """Parametrized addition tests."""
        assert add(a, b) == expected


class TestDivide:
    """Tests for the divide function."""

    def test_divide_normal(self):
        """Test normal division."""
        assert divide(10, 2) == 5.0

    def test_divide_by_zero(self):
        """Test division by zero raises error."""
        with pytest.raises(ValueError, match="Cannot divide by zero"):
            divide(1, 0)
'''
