.PHONY: install test lint build clean

install:
	pip install -e ".[dev]"

test:
	pytest -v --tb=short

test-cov:
	pytest -v --cov=mimo_testgen --cov-report=term-missing --cov-report=html

lint:
	ruff check mimo_testgen/ tests/
	ruff format --check mimo_testgen/ tests/

format:
	ruff format mimo_testgen/ tests/

build:
	python -m build

clean:
	rm -rf dist/ build/ *.egg-info .pytest_cache .ruff_cache htmlcov .coverage
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
