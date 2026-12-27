"""Disk cache for raw API responses used by the paper collector."""

import hashlib
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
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
        temporary_path: Path | None = None
        try:
            with NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self._directory,
                prefix=f".{path.name}.",
                suffix=".tmp",
                delete=False,
            ) as temporary_file:
                temporary_path = Path(temporary_file.name)
                json.dump(
                    {"request": request, "response": response},
                    temporary_file,
                    indent=2,
                    sort_keys=True,
                )
                temporary_file.write("\n")
            temporary_path.replace(path)
        finally:
            if temporary_path is not None and temporary_path.exists():
                temporary_path.unlink()

    def _path_for(self, request: str) -> Path:
        digest = hashlib.sha256(request.encode("utf-8")).hexdigest()
        return self._directory / f"{digest}.json"
