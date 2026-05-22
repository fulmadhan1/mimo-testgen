"""CLI interface for mimo-testgen using Click."""

import sys
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.panel import Panel

from . import __version__
from .config import Config
from .generator import generate_tests
from .analyzer import analyze, print_report

console = Console()


@click.group()
@click.version_option(version=__version__, prog_name="mimo-testgen")
@click.option("--config", "config_path", type=click.Path(), default=None, help="Path to config file")
@click.option("--verbose", "-v", is_flag=True, help="Enable verbose output")
@click.pass_context
def cli(ctx: click.Context, config_path: Optional[str], verbose: bool) -> None:
    """mimo-testgen — AI-powered test generation using MiMo V2.5-Pro.

    Generate comprehensive unit tests for Python code using the power of
    Xiaomi's MiMo V2.5-Pro model. Supports pytest and unittest frameworks.
    """
    ctx.ensure_object(dict)
    path = Path(config_path) if config_path else None
    ctx.obj["config"] = Config.load(path)
    ctx.obj["config"].verbose = verbose
    if verbose:
        console.print("[dim]Verbose mode enabled[/]")


@cli.command()
@click.argument("source", type=click.Path(exists=True))
@click.option("--output", "-o", type=click.Path(), default=None, help="Output directory for tests")
@click.option("--framework", "-f", type=click.Choice(["pytest", "unittest"]), default=None)
@click.option("--edge-cases/--no-edge-cases", default=None, help="Include edge case tests")
@click.option("--mocks/--no-mocks", default=None, help="Include mock-based tests")
@click.option("--instructions", "-i", type=str, default=None, help="Extra instructions for the model")
@click.pass_context
def generate(
    ctx: click.Context,
    source: str,
    output: Optional[str],
    framework: Optional[str],
    edge_cases: Optional[bool],
    mocks: Optional[bool],
    instructions: Optional[str],
) -> None:
    """Generate unit tests for a Python source file.

    SOURCE is the path to the Python file to generate tests for.
    """
    config: Config = ctx.obj["config"]

    if framework:
        config.framework = framework
    if edge_cases is not None:
        config.include_edge_cases = edge_cases
    if mocks is not None:
        config.include_mocks = mocks

    issues = config.validate()
    if issues:
        for issue in issues:
            console.print(f"[bold red]Error:[/] {issue}")
        sys.exit(1)

    try:
        result = generate_tests(
            source_path=source,
            config=config,
            output_dir=output,
            extra_instructions=instructions,
        )

        console.print()
        console.print(Panel(
            f"[green]Source:[/] {result.source_file}\n"
            f"[green]Tests:[/]  {result.test_file}\n"
            f"[green]Functions found:[/] {result.function_count}\n"
            f"[green]Tests generated:[/] {result.test_count}\n"
            f"[green]Framework:[/] {result.framework}",
            title="✨ Generation Complete",
            border_style="green",
        ))
    except Exception as e:
        console.print(f"[bold red]Error:[/] {e}")
        sys.exit(1)


@cli.command()
@click.argument("source", type=click.Path(exists=True))
@click.argument("tests", type=click.Path(exists=True))
@click.option("--run/--no-run", default=False, help="Actually run the tests for real coverage")
@click.pass_context
def analyze_cmd(ctx: click.Context, source: str, tests: str, run: bool) -> None:
    """Analyze test quality and coverage.

    SOURCE is the original Python file, TESTS is the test file.
    """
    try:
        report = analyze(source, tests, run_tests=run)
        print_report(report)
    except Exception as e:
        console.print(f"[bold red]Error:[/] {e}")
        sys.exit(1)


@cli.command(name="batch")
@click.argument("directory", type=click.Path(exists=True))
@click.option("--output", "-o", type=click.Path(), default=None, help="Output directory for all tests")
@click.option("--pattern", "-p", type=str, default="*.py", help="File glob pattern")
@click.option("--exclude", "-e", type=str, multiple=True, help="Patterns to exclude")
@click.pass_context
def batch_generate(
    ctx: click.Context,
    directory: str,
    output: Optional[str],
    pattern: str,
    exclude: tuple[str, ...],
) -> None:
    """Generate tests for all Python files in a directory.

    DIRECTORY is the path to scan for Python files.
    """
    config: Config = ctx.obj["config"]

    issues = config.validate()
    if issues:
        for issue in issues:
            console.print(f"[bold red]Error:[/] {issue}")
        sys.exit(1)

    dir_path = Path(directory)
    files = sorted(dir_path.rglob(pattern))

    # Filter out test files, __pycache__, and excluded patterns
    files = [
        f for f in files
        if not f.name.startswith("test_")
        and "__pycache__" not in str(f)
        and ".venv" not in str(f)
        and not any(ex in str(f) for ex in exclude)
    ]

    if not files:
        console.print("[yellow]No matching Python files found.[/]")
        return

    console.print(f"[bold]Found {len(files)} file(s) to process[/]")

    results = []
    for i, file_path in enumerate(files, 1):
        console.print(f"\n[bold cyan][{i}/{len(files)}][/] Processing {file_path.name}...")
        try:
            result = generate_tests(
                source_path=file_path,
                config=config,
                output_dir=output,
            )
            results.append(result)
        except Exception as e:
            console.print(f"  [red]✗ Failed:[/] {e}")

    # Summary
    console.print()
    total_tests = sum(r.test_count for r in results)
    console.print(Panel(
        f"[green]Files processed:[/] {len(results)}/{len(files)}\n"
        f"[green]Total tests generated:[/] {total_tests}",
        title="Batch Generation Summary",
        border_style="green",
    ))


@cli.command(name="config")
@click.option("--set-key", type=str, default=None, help="Set API key")
@click.option("--show", is_flag=True, help="Show current configuration")
@click.pass_context
def config_cmd(ctx: click.Context, set_key: Optional[str], show: bool) -> None:
    """Manage mimo-testgen configuration."""
    config: Config = ctx.obj["config"]

    if set_key:
        config.api_key = set_key
        config.save()
        console.print("[green]✓[/] API key saved")

    if show or not set_key:
        config_data = {
            "API Key": f"{'*' * 8}{config.api_key[-4:]}" if config.api_key else "(not set)",
            "API Base": config.api_base,
            "Model": config.model,
            "Framework": config.framework,
            "Max Tokens": config.max_tokens,
            "Temperature": config.temperature,
            "Edge Cases": config.include_edge_cases,
            "Mocks": config.include_mocks,
        }
        for key, val in config_data.items():
            console.print(f"  [cyan]{key}:[/] {val}")


def main() -> None:
    """Entry point for the CLI."""
    cli()


if __name__ == "__main__":
    main()
