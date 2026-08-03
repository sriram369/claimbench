"""Synthetic in-memory file-storage environment."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Mapping

from agent_reliability_bench.core.models import EnvironmentOutcome, StateChange

from ._common import record_dict, require


@dataclass(frozen=True, slots=True)
class StoredFile:
    path: str
    content: str
    media_type: str = "text/plain"


class FileEnvironment:
    name = "files"

    def __init__(self, files: Iterable[StoredFile] = ()) -> None:
        self._files = {file.path: file for file in files}

    def execute(self, operation: str, arguments: Mapping[str, Any]) -> EnvironmentOutcome:
        handlers = {
            "list_files": self._list_files,
            "read_file": self._read_file,
            "write_file": self._write_file,
            "delete_file": self._delete_file,
        }
        if operation not in handlers:
            raise ValueError(f"unsupported files operation: {operation}")
        return handlers[operation](arguments)

    def snapshot(self) -> Mapping[str, Any]:
        return {"files": [record_dict(self._files[path]) for path in sorted(self._files)]}

    def _list_files(self, arguments: Mapping[str, Any]) -> EnvironmentOutcome:
        prefix = arguments.get("prefix", "")
        if not isinstance(prefix, str):
            raise TypeError("argument prefix must be str")
        return EnvironmentOutcome([path for path in sorted(self._files) if path.startswith(prefix)])

    def _read_file(self, arguments: Mapping[str, Any]) -> EnvironmentOutcome:
        path = require(arguments, "path")
        return EnvironmentOutcome(record_dict(self._get(path)))

    def _write_file(self, arguments: Mapping[str, Any]) -> EnvironmentOutcome:
        path = require(arguments, "path")
        before = record_dict(self._files[path]) if path in self._files else None
        stored_file = StoredFile(
            path=path,
            content=require(arguments, "content"),
            media_type=arguments.get("media_type", "text/plain"),
        )
        if not isinstance(stored_file.media_type, str):
            raise TypeError("argument media_type must be str")
        self._files[path] = stored_file
        after = record_dict(stored_file)
        return EnvironmentOutcome(
            after,
            (StateChange("file", path, "updated" if before else "created", before, after),),
        )

    def _delete_file(self, arguments: Mapping[str, Any]) -> EnvironmentOutcome:
        path = require(arguments, "path")
        before = record_dict(self._get(path))
        del self._files[path]
        return EnvironmentOutcome(
            {"path": path, "deleted": True},
            (StateChange("file", path, "deleted", before, None),),
        )

    def _get(self, path: str) -> StoredFile:
        if path not in self._files:
            raise ValueError(f"file not found: {path}")
        return self._files[path]
