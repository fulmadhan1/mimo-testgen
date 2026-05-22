# mimo-testgen

**AI-powered test generation using Xiaomi MiMo V2.5-Pro**

Generate comprehensive unit tests for Python code automatically. Feed it a source file, and it uses MiMo V2.5-Pro to produce well-structured pytest or unittest tests covering happy paths, edge cases, and error handling.

## Architecture

```
┌──────────────────────────────────────────────────┐
│                   CLI (click)                     │
│         generate │ analyze │ batch                │
└──────┬───────────┴────┬────┴──────────┬───────────┘
       │                │               │
       ▼                ▼               ▼
┌──────────┐   ┌─────────────┐  ┌─────────────┐
│Generator │   │  Analyzer   │  │  Batch      │
│  Engine  │   │  (coverage  │  │  Processor  │
│          │   │   & quality)│  │             │
└────┬─────┘   └──────┬──────┘  └──────┬──────┘
     │                │                │
     ▼                ▼                ▼
┌──────────────────────────────────────────────────┐
│           MiMo V2.5-Pro API (httpx)              │
│     Chat completions with prompt templates        │
└──────────────────────────────────────────────────┘
```

## Features

- 🧪 **Single file generation** — `mimo-testgen generate calculator.py`
- 📊 **Test analysis** — quality scoring, function coverage, suggestions
- 📦 **Batch processing** — generate tests for entire directories
- 🎯 **Framework support** — pytest and unittest output
- 🔧 **Configurable** — API settings, temperature, edge case inclusion
- 🎨 **Rich output** — beautiful terminal UI with progress indicators
- 🪝 **CI/CD ready** — GitHub Actions workflow included

## Installation

```bash
# From source
git clone https://github.com/fulmadhan1/mimo-testgen.git
cd mimo-testgen
pip install -e ".[dev]"

# Set your API key
export MIMO_API_KEY="your-mimo-api-key"
# or
mimo-testgen config --set-key "your-mimo-api-key"
```

## Usage

### Generate tests for a single file

```bash
mimo-testgen generate my_module.py
mimo-testgen generate my_module.py --framework unittest
mimo-testgen generate my_module.py -o tests/ --no-mocks
mimo-testgen generate my_module.py -i "Focus on boundary conditions"
```

### Analyze existing tests

```bash
mimo-testgen analyze source.py tests/test_source.py
mimo-testgen analyze source.py tests/test_source.py --run  # actually run pytest
```

### Batch generate for a directory

```bash
mimo-testgen batch src/
mimo-testgen batch src/ -o tests/ --pattern "*.py" -e "__init__" -e "conftest"
```

### Manage configuration

```bash
mimo-testgen config --show
mimo-testgen config --set-key sk-your-key-here
```

## Examples

Given this input file `examples/calculator.py`:

```python
def divide(a: float, b: float) -> float:
    if b == 0:
        raise ValueError("Cannot divide by zero")
    return a / b
```

Running `mimo-testgen generate examples/calculator.py` produces:

```python
import pytest
from calculator import divide


class TestDivide:
    def test_divide_positive_numbers(self):
        assert divide(10, 2) == 5.0

    def test_divide_negative_result(self):
        assert divide(-10, 2) == -5.0

    def test_divide_by_zero_raises(self):
        with pytest.raises(ValueError, match="Cannot divide by zero"):
            divide(1, 0)

    @pytest.mark.parametrize("a,b,expected", [
        (0, 5, 0.0),
        (1, 3, pytest.approx(0.333, rel=1e-2)),
        (100, 1, 100.0),
    ])
    def test_divide_parametrized(self, a, b, expected):
        assert divide(a, b) == expected
```

## Configuration

| Setting          | Default                      | Description                 |
|-----------------|------------------------------|-----------------------------|
| `api_key`       | `$MIMO_API_KEY`              | MiMo API authentication key |
| `api_base`      | `https://api.mimo.xiaomi.com/v1` | API base URL           |
| `model`         | `MiMo-V2.5-Pro`             | Model to use               |
| `framework`     | `pytest`                     | Test framework output       |
| `max_tokens`    | `4096`                       | Max response tokens         |
| `temperature`   | `0.3`                        | Generation temperature      |
| `edge_cases`    | `true`                       | Include edge case tests     |
| `mocks`         | `true`                       | Include mock-based tests    |

## Development

```bash
make install    # Install with dev dependencies
make test       # Run test suite
make lint       # Run ruff linter
make build      # Build distribution package
```

## License

MIT
