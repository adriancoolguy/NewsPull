from __future__ import annotations

import os
import re

ENV_PATTERN = re.compile(r"\$\{([A-Z0-9_]+)\}")


def expand_env_value(value: str) -> str:
    def replace(match: re.Match[str]) -> str:
        return os.environ.get(match.group(1), "")

    return ENV_PATTERN.sub(replace, value)


def expand_env_mapping(values: dict[str, str]) -> dict[str, str]:
    return {key: expand_env_value(value) for key, value in values.items()}

