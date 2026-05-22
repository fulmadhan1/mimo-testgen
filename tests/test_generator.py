"""Tests for the generator module."""

import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

from mimo_testgen.generator import (
    read_source,
    extract_code_block,
    count_tests,
    count_functions,
    generate_tests,
)
from mimo_testgen.config import Config


class TestReadSource:
    """Tests for reading source files."""

    def test_read_valid_file(self, sample_source):
        """Test reading a valid Python file."""
        content = read_source(sample_source)
        assert "def add" in content
        assert "class Calculator" in content

    def test_read_nonexistent_file(self):
        """Test reading a file that doesn't exist."""
        with pytest.raises(FileNotFoundError):
            read_source("/nonexistent/file.py")

    def test_read_non_python_file(self, tmp_path):
        """Test reading a non-Python file."""
        txt_file = tmp_path / "readme.txt"
        txt_file.write_text("not python")
        with pytest.raises(ValueError, match="Expected a .py file"):
            read_source(txt_file)


class TestExtractCodeBlock:
    """Tests for extracting code from LLM responses."""

    def test_extract_markdown_python_block(self):
        """Test extraction from ```python block."""
        response = 'Here are the tests:\n```python\ndef test_one():\n    assert True\n```\nDone!'
        result = extract_code_block(response)
        assert result == "def test_one():\n    assert True"

    def test_extract_generic_code_block(self):
        """Test extraction from ``` block without language tag."""
        response = '```\nimport pytest\n\ndef test_example():\n    assert 1 == 1\n```'
        result = extract_code_block(response)
        assert "import pytest" in result

    def test_extract_raw_python(self):
        """Test extraction of raw Python without code fences."""
        response = "import pytest\n\ndef test_raw():\n    assert True"
        result = extract_code_block(response)
        assert "import pytest" in result
        assert "def test_raw()" in result

    def test_extract_multiple_blocks_returns_longest(self):
        """Test that multiple blocks returns the longest one."""
        response = (
            '```\nshort\n```\n\n'
            '```python\nimport pytest\n\ndef test_one():\n    assert 1 == 1\n\ndef test_two():\n    assert 2 == 2\n```'
        )
        result = extract_code_block(response)
        assert "test_two" in result


class TestCountTests:
    """Tests for counting test functions."""

    def test_count_multiple_tests(self):
        code = "def test_a(): pass\ndef test_b(): pass\ndef test_c(): pass"
        assert count_tests(code) == 3

    def test_count_no_tests(self):
        code = "def helper(): pass\nclass Foo: pass"
        assert count_tests(code) == 0

    def test_count_ignores_non_test_defs(self):
        code = "def test_one(): pass\ndef helper(): pass\ndef test_two(): pass"
        assert count_tests(code) == 2


class TestCountFunctions:
    """Tests for counting source functions."""

    def test_count_functions_and_classes(self):
        code = "def foo(): pass\ndef bar(): pass\nclass Baz: pass"
        assert count_functions(code) == 3

    def test_count_nothing(self):
        code = "x = 1\ny = 2"
        assert count_functions(code) == 0


class TestGenerateTests:
    """Integration-level tests for test generation."""

    @patch("mimo_testgen.generator.call_mimo_api_sync")
    def test_generate_creates_file(self, mock_api, sample_source, sample_config, tmp_path):
        """Test that generate_tests creates an output file."""
        mock_api.return_value = (
            '```python\nimport pytest\nfrom calculator import add\n\n'
            'def test_add():\n    assert add(1, 2) == 3\n```'
        )

        result = generate_tests(
            source_path=sample_source,
            config=sample_config,
            output_dir=tmp_path,
        )

        assert Path(result.test_file).exists()
        assert result.test_count == 1
        assert result.function_count > 0

    @patch("mimo_testgen.generator.call_mimo_api_sync")
    def test_generate_default_output_dir(self, mock_api, sample_source, sample_config):
        """Test that tests go next to source by default."""
        mock_api.return_value = "```python\ndef test_placeholder():\n    assert True\n```"

        result = generate_tests(
            source_path=sample_source,
            config=sample_config,
        )

        expected = sample_source.parent / "test_calculator.py"
        assert Path(result.test_file) == expected
        # Cleanup
        expected.unlink(missing_ok=True)

    @patch("mimo_testgen.generator.call_mimo_api_sync")
    def test_generate_with_extra_instructions(self, mock_api, sample_source, sample_config, tmp_path):
        """Test passing extra instructions to generation."""
        mock_api.return_value = "```python\ndef test_edge():\n    assert True\n```"

        result = generate_tests(
            source_path=sample_source,
            config=sample_config,
            output_dir=tmp_path,
            extra_instructions="Focus on edge cases for the divide function",
        )

        assert Path(result.test_file).exists()
        # Verify the API was called with our instructions in the prompt
        call_args = mock_api.call_args[0][0]
        assert "edge cases for the divide function" in call_args
