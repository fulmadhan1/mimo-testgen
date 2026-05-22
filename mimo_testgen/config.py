"""Configuration management for mimo-testgen."""

import os
import json
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional

CONFIG_DIR = Path.home() / ".config" / "mimo-testgen"
CONFIG_FILE = CONFIG_DIR / "config.json"
DEFAULT_API_BASE = "https://api.mimo.xiaomi.com/v1"


@dataclass
class Config:
    """Application configuration."""
    api_key: str = ""
    api_base: str = DEFAULT_API_BASE
    model: str = "MiMo-V2.5-Pro"
    framework: str = "pytest"
    max_tokens: int = 4096
    temperature: float = 0.3
    include_edge_cases: bool = True
    include_mocks: bool = True
    verbose: bool = False

    @classmethod
    def load(cls, config_path: Optional[Path] = None) -> "Config":
        """Load config from file, merging with env vars and defaults."""
        path = config_path or CONFIG_FILE
        data = {}
        if path.exists():
            with open(path) as f:
                data = json.load(f)

        env_key = os.environ.get("MIMO_API_KEY", "")
        if env_key:
            data["api_key"] = env_key

        valid_fields = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in data.items() if k in valid_fields}
        return cls(**filtered)

    def save(self, config_path: Optional[Path] = None) -> None:
        """Save current config to file."""
        path = config_path or CONFIG_FILE
        path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "api_key": self.api_key,
            "api_base": self.api_base,
            "model": self.model,
            "framework": self.framework,
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
            "include_edge_cases": self.include_edge_cases,
            "include_mocks": self.include_mocks,
        }
        with open(path, "w") as f:
            json.dump(data, f, indent=2)

    def validate(self) -> list[str]:
        """Validate configuration, returning list of issues."""
        issues = []
        if not self.api_key:
            issues.append("No API key configured. Set MIMO_API_KEY or run 'mimo-testgen config --set-key <key>'")
        if self.framework not in ("pytest", "unittest"):
            issues.append(f"Unsupported framework: {self.framework}. Use 'pytest' or 'unittest'")
        if self.temperature < 0 or self.temperature > 2:
            issues.append(f"Temperature {self.temperature} out of range [0, 2]")
        return issues
