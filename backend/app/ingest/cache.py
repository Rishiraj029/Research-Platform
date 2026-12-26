"""Disk cache for raw API responses used by the paper collector."""

import hashlib
import json
from pathlib import Path
from typing import Any


class RawResponseCache:
    """Store responses by request description without ever storing API keys."""

    def __init__(self, directory: Path) -> None:
        self._directory = directory

    def get(self, request: str) -> dict[str, Any] | list[Any] | None:
        path = self._path_for(request)
        if not path.exists():
            return None

        stored = json.loads(path.read_text(encoding="utf-8"))
        return stored["response"]

    def put(self, request: str, response: dict[str, Any] | list[Any]) -> None:
        self._directory.mkdir(parents=True, exist_ok=True)
        path = self._path_for(request)
        path.write_text(
            json.dumps({"request": request, "response": response}, indent=2, sort_keys=True),
            encoding="utf-8",
        )

    def clear(self) -> int:
        if not self._directory.exists():
            return 0

        paths = list(self._directory.glob("*.json"))
        for path in paths:
            path.unlink()
        return len(paths)

    def _path_for(self, request: str) -> Path:
        digest = hashlib.sha256(request.encode("utf-8")).hexdigest()
        return self._directory / f"{digest}.json"
