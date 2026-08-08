"""Loads local, gitignored secrets (IBM Quantum API token) without adding a
python-dotenv dependency. Never print/log the token value."""

from __future__ import annotations

import os
from pathlib import Path

ENV_PATH = Path(__file__).resolve().parent.parent / ".env"


def _load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip())


def get_ibm_token() -> str:
    _load_dotenv(ENV_PATH)
    token = os.environ.get("IBM_QUANTUM_TOKEN")
    if not token:
        raise RuntimeError(
            f"IBM_QUANTUM_TOKEN not set and no token found in {ENV_PATH}. "
            "Add IBM_QUANTUM_TOKEN=<your token> to that file."
        )
    return token
