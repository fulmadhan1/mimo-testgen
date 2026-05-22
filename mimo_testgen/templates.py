"""Prompt templates for test generation."""

from typing import Optional


SYSTEM_PROMPT = """You are an expert Python test engineer. You generate comprehensive, \
well-structured unit tests that cover happy paths, edge cases, error handling, and boundary conditions.

Rules:
- Output ONLY valid Python test code, no explanations outside code blocks
- Use descriptive test names that explain what is being tested
- Include docstrings explaining the purpose of each test
- Group related tests into classes when appropriate
- Use parametrize for testing multiple similar inputs
- Include fixtures where setup/teardown is needed
- Test both success and failure scenarios
- Import only standard library + the module under test"""


def build_test_prompt(
    source_code: str,
    framework: str = "pytest",
    filename: str = "module.py",
    include_edge_cases: bool = True,
    include_mocks: bool = True,
    extra_instructions: Optional[str] = None,
) -> str:
    """Build the user prompt for test generation."""
    parts = [
        f"Generate comprehensive {framework} tests for the following Python module.\n",
        f"Source file: `{filename}`\n",
        f"```python\n{source_code}\n```\n",
        f"Requirements:",
        f"- Use {framework} as the test framework",
        f"- Cover all public functions and classes",
        f"- Test normal inputs and expected outputs",
    ]

    if include_edge_cases:
        parts.append("- Include edge cases: empty inputs, None values, boundary values, type errors")
    if include_mocks:
        parts.append("- Use unittest.mock for external dependencies (I/O, network, database)")
    if extra_instructions:
        parts.append(f"- Additional instructions: {extra_instructions}")

    parts.append("\nGenerate the complete test file:")
    return "\n".join(parts)


def build_analysis_prompt(source_code: str, test_code: str) -> str:
    """Build prompt for analyzing test coverage and quality."""
    return f"""Analyze the test coverage and quality of the following test suite.

Source code:
```python
{source_code}
```

Tests:
```python
{test_code}
```

Provide a JSON analysis with these fields:
- "coverage_score": int (0-100) estimated line coverage
- "branch_score": int (0-100) estimated branch coverage
- "quality_score": int (0-100) overall test quality
- "covered_functions": list of function names tested
- "missing_tests": list of untested functions or scenarios
- "suggestions": list of improvement suggestions
- "strengths": list of what the tests do well"""


def build_improvement_prompt(source_code: str, test_code: str, analysis: dict) -> str:
    """Build prompt to improve tests based on analysis."""
    missing = ", ".join(analysis.get("missing_tests", []))
    suggestions = "\n".join(f"- {s}" for s in analysis.get("suggestions", []))

    return f"""Improve the following test suite based on this analysis.

Missing coverage: {missing}

Suggestions:
{suggestions}

Original source:
```python
{source_code}
```

Current tests:
```python
{test_code}
```

Generate an improved test file that addresses the gaps:"""
