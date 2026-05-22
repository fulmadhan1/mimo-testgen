"""Example: String utility functions for demonstrating test generation."""

import re
from typing import Optional


def slugify(text: str) -> str:
    """Convert text to a URL-friendly slug.

    Examples:
        >>> slugify("Hello World!")
        'hello-world'
        >>> slugify("  Multiple   Spaces  ")
        'multiple-spaces'
    """
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_]+", "-", text)
    text = re.sub(r"-+", "-", text)
    return text.strip("-")


def truncate(text: str, max_length: int, suffix: str = "...") -> str:
    """Truncate text to max_length, appending suffix if truncated.

    Raises:
        ValueError: If max_length is less than suffix length.
    """
    if max_length < len(suffix):
        raise ValueError(
            f"max_length ({max_length}) must be >= suffix length ({len(suffix)})"
        )
    if len(text) <= max_length:
        return text
    return text[: max_length - len(suffix)] + suffix


def extract_emails(text: str) -> list[str]:
    """Extract all email addresses from a string."""
    pattern = r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"
    return re.findall(pattern, text)


def mask_email(email: str) -> str:
    """Mask an email address for privacy.

    Examples:
        >>> mask_email("user@example.com")
        'u***@example.com'
        >>> mask_email("ab@domain.org")
        'a***@domain.org'
    """
    if "@" not in email:
        raise ValueError(f"Invalid email: {email}")
    local, domain = email.split("@", 1)
    if len(local) == 0:
        raise ValueError(f"Empty local part in email: {email}")
    return f"{local[0]}***@{domain}"


def camel_to_snake(name: str) -> str:
    """Convert camelCase or PascalCase to snake_case.

    Examples:
        >>> camel_to_snake("myFunctionName")
        'my_function_name'
        >>> camel_to_snake("HTTPResponse")
        'http_response'
    """
    s1 = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s1).lower()


def count_words(text: str) -> dict[str, int]:
    """Count occurrences of each word in text.

    Returns a dict mapping lowercase words to their counts.
    Punctuation is stripped from words before counting.
    """
    words = re.findall(r"[a-zA-Z']+", text.lower())
    counts: dict[str, int] = {}
    for word in words:
        counts[word] = counts.get(word, 0) + 1
    return counts
