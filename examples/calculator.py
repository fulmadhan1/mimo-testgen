"""Example: A simple calculator module for demonstrating test generation."""


def add(a: int, b: int) -> int:
    """Add two numbers together."""
    return a + b


def subtract(a: int, b: int) -> int:
    """Subtract b from a."""
    return a - b


def multiply(a: int, b: int) -> int:
    """Multiply two numbers."""
    return a * b


def divide(a: float, b: float) -> float:
    """Divide a by b.

    Raises:
        ValueError: If b is zero.
    """
    if b == 0:
        raise ValueError("Cannot divide by zero")
    return a / b


def factorial(n: int) -> int:
    """Compute factorial of n.

    Raises:
        ValueError: If n is negative.
        TypeError: If n is not an integer.
    """
    if not isinstance(n, int):
        raise TypeError("n must be an integer")
    if n < 0:
        raise ValueError("n must be non-negative")
    if n <= 1:
        return 1
    return n * factorial(n - 1)


class Calculator:
    """A stateful calculator with history tracking."""

    OPERATIONS = {
        "add": add,
        "sub": subtract,
        "mul": multiply,
        "div": divide,
    }

    def __init__(self):
        self.history: list[dict] = []

    def compute(self, operation: str, a: float, b: float) -> float:
        """Perform a named operation and record in history.

        Raises:
            ValueError: If the operation is unknown.
        """
        if operation not in self.OPERATIONS:
            raise ValueError(
                f"Unknown operation '{operation}'. "
                f"Available: {', '.join(self.OPERATIONS)}"
            )
        func = self.OPERATIONS[operation]
        result = func(a, b)
        self.history.append({
            "operation": operation,
            "a": a,
            "b": b,
            "result": result,
        })
        return result

    def get_history(self) -> list[dict]:
        """Return computation history."""
        return list(self.history)

    def clear_history(self) -> None:
        """Clear all history."""
        self.history.clear()
