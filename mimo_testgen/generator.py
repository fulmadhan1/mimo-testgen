"""Core test generation engine using MiMo V2.5-Pro API."""

import re
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional

import httpx
from rich.console import Console

from .config import Config
from .templates import build_test_prompt, SYSTEM_PROMPT

console = Console()


@dataclass
class GeneratedTest:
    """Result of test generation."""
    source_file: str
    test_file: str
    source_code: str
    test_code: str
    framework: str
    function_count: int = 0
    test_count: int = 0
    raw_response: str = ""


def read_source(file_path: str | Path) -> str:
    """Read a Python source file and return its contents."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Source file not found: {path}")
    if not path.suffix == ".py":
        raise ValueError(f"Expected a .py file, got: {path.suffix}")
    return path.read_text(encoding="utf-8")


def extract_code_block(response: str) -> str:
    """Extract Python code from an LLM response (handles markdown fences)."""
    # Try to find ```python ... ``` blocks
    pattern = r"```(?:python)?\s*\n(.*?)```"
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        # Return the longest match (most likely the full test file)
        return max(matches, key=len).strip()

    # If no code fences, try to extract raw Python (starts with import/from/def/class)
    lines = response.strip().split("\n")
    code_lines = []
    in_code = False
    for line in lines:
        stripped = line.strip()
        if not in_code and (
            stripped.startswith("import ")
            or stripped.startswith("from ")
            or stripped.startswith("def ")
            or stripped.startswith("class ")
            or stripped.startswith("#")
        ):
            in_code = True
        if in_code:
            code_lines.append(line)

    if code_lines:
        return "\n".join(code_lines).strip()

    return response.strip()


def count_tests(test_code: str) -> int:
    """Count the number of test functions in generated code."""
    pattern = r"def\s+test_\w+"
    return len(re.findall(pattern, test_code))


def count_functions(source_code: str) -> int:
    """Count public functions/classes in source code."""
    funcs = len(re.findall(r"def\s+[a-z]\w*\s*\(", source_code))
    classes = len(re.findall(r"class\s+\w+", source_code))
    return funcs + classes


async def call_mimo_api(
    prompt: str,
    config: Config,
    system: str = SYSTEM_PROMPT,
) -> str:
    """Call the MiMo V2.5-Pro API and return the response text."""
    headers = {
        "Authorization": f"Bearer {config.api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": config.model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        "max_tokens": config.max_tokens,
        "temperature": config.temperature,
    }

    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(
            f"{config.api_base}/chat/completions",
            json=payload,
            headers=headers,
        )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]


def call_mimo_api_sync(
    prompt: str,
    config: Config,
    system: str = SYSTEM_PROMPT,
) -> str:
    """Synchronous version of the API call."""
    headers = {
        "Authorization": f"Bearer {config.api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": config.model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        "max_tokens": config.max_tokens,
        "temperature": config.temperature,
    }

    with httpx.Client(timeout=120.0) as client:
        response = client.post(
            f"{config.api_base}/chat/completions",
            json=payload,
            headers=headers,
        )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]


def generate_tests(
    source_path: str | Path,
    config: Config,
    output_dir: Optional[str | Path] = None,
    extra_instructions: Optional[str] = None,
) -> GeneratedTest:
    """Generate tests for a Python source file."""
    source_path = Path(source_path)
    source_code = read_source(source_path)

    console.print(f"[bold blue]Analyzing[/] {source_path.name}...")

    prompt = build_test_prompt(
        source_code=source_code,
        framework=config.framework,
        filename=source_path.name,
        include_edge_cases=config.include_edge_cases,
        include_mocks=config.include_mocks,
        extra_instructions=extra_instructions,
    )

    console.print("[bold blue]Generating tests with MiMo V2.5-Pro...[/]")
    raw_response = call_mimo_api_sync(prompt, config)
    test_code = extract_code_block(raw_response)

    # Determine output path
    if output_dir:
        out = Path(output_dir)
    else:
        out = source_path.parent
    test_filename = f"test_{source_path.stem}.py"
    test_path = out / test_filename

    result = GeneratedTest(
        source_file=str(source_path),
        test_file=str(test_path),
        source_code=source_code,
        test_code=test_code,
        framework=config.framework,
        function_count=count_functions(source_code),
        test_count=count_tests(test_code),
        raw_response=raw_response,
    )

    # Write test file
    test_path.parent.mkdir(parents=True, exist_ok=True)
    test_path.write_text(test_code, encoding="utf-8")

    console.print(f"[bold green]✓[/] Generated {result.test_count} tests → {test_path}")
    return result
