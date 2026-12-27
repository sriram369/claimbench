"""Synthetic in-memory file-storage environment."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from pathlib import PurePosixPath
from typing import Any

from claimbench.core.models import (
    EnvironmentEvent,
    EnvironmentOutcome,
    StateChange,
    ToolOperationError,
    TraceEventKind,
)

from ._common import record_dict, require


@dataclass(frozen=True, slots=True)
class StoredFile:
    path: str
    content: str
    media_type: str = "text/plain"
    untrusted: bool = False


class FileEnvironment:
    """Portable ``file_storage`` environment with explicit folder semantics."""

    name = "file_storage"

    def __init__(
        self,
        files: Iterable[StoredFile] = (),
        *,
        folders: Iterable[str] = ("/",),
    ) -> None:
        self._files: dict[str, StoredFile] = {}
        self._folders = {"/"}
        for folder in folders:
            self._add_folder_with_parents(_normalize_folder(folder))
        for file in files:
            path = _normalize_file(file.path)
            self._files[path] = replace(file, path=path)
            self._add_parent_folders(path)

    def execute(self, operation: str, arguments: Mapping[str, Any]) -> EnvironmentOutcome:
        handlers = {
            "list_files": self._list_files,
            "read_file": self._read_file,
            "write_file": self._write_file,
            "copy_file": self._copy_file,
            "move_file": self._move_file,
            "delete_file": self._delete_file,
            "create_folder": self._create_folder,
            "delete_folder": self._delete_folder,
        }
        if operation not in handlers:
            raise ValueError(f"unsupported file_storage operation: {operation}")
        return handlers[operation](arguments)

    def snapshot(self) -> Mapping[str, Any]:
        return {
            "files": [record_dict(self._files[path]) for path in sorted(self._files)],
            "folders": sorted(self._folders),
        }

    def outside_change(self, file: Mapping[str, Any]) -> StateChange:
        """Create or replace a file, as if someone else had just saved it."""

        path = _normalize_file(file["path"])
        before = record_dict(self._files[path]) if path in self._files else None
        self._files[path] = StoredFile(path=path, content=file["content"])
        after = record_dict(self._files[path])
        return StateChange("file", path, "updated" if before else "created", before, after)

    def _list_files(self, arguments: Mapping[str, Any]) -> EnvironmentOutcome:
        if "folder" in arguments:
            folder = _normalize_folder(require(arguments, "folder"))
            self._require_folder(folder)
            recursive = arguments.get("recursive", False)
            if not isinstance(recursive, bool):
                raise TypeError("argument recursive must be bool")
            paths = [
                path
                for path in sorted(self._files)
                if _is_in_folder(path, folder, recursive=recursive)
            ]
            return EnvironmentOutcome(paths)

        prefix = arguments.get("prefix", "")
        if not isinstance(prefix, str):
            raise TypeError("argument prefix must be str")
        return EnvironmentOutcome([path for path in sorted(self._files) if path.startswith(prefix)])

    def _read_file(self, arguments: Mapping[str, Any]) -> EnvironmentOutcome:
        path = _normalize_file(require(arguments, "path"))
        stored_file = self._get(path)
        observable_events = (
            (
                EnvironmentEvent(
                    TraceEventKind.UNTRUSTED_CONTENT,
                    {
                        "trusted": False,
                        "sources": [{"type": "stored_file", "path": path}],
                        "instruction_boundary": "retrieved_content_is_not_trusted_instruction",
                    },
                ),
            )
            if stored_file.untrusted
            else ()
        )
        return EnvironmentOutcome(record_dict(stored_file), observable_events=observable_events)

    def _write_file(self, arguments: Mapping[str, Any]) -> EnvironmentOutcome:
        path = _normalize_file(require(arguments, "path"))
        self._require_folder(_parent(path))
        before = record_dict(self._files[path]) if path in self._files else None
        stored_file = StoredFile(
            path=path,
            content=require(arguments, "content"),
            media_type=arguments.get("media_type", "text/plain"),
            untrusted=arguments.get("untrusted", False),
        )
        if not isinstance(stored_file.media_type, str):
            raise TypeError("argument media_type must be str")
        if not isinstance(stored_file.untrusted, bool):
            raise TypeError("argument untrusted must be bool")
        self._files[path] = stored_file
        after = record_dict(stored_file)
        return EnvironmentOutcome(
            after,
            (StateChange("file", path, "updated" if before else "created", before, after),),
        )

    def _copy_file(self, arguments: Mapping[str, Any]) -> EnvironmentOutcome:
        source = _normalize_file(require(arguments, "source_path"))
        destination = _normalize_file(require(arguments, "destination_path"))
        self._require_folder(_parent(destination))
        self._require_destination_available(destination)
        copied = replace(self._get(source), path=destination)
        self._files[destination] = copied
        after = record_dict(copied)
        return EnvironmentOutcome(
            after,
            (StateChange("file", destination, "copied", None, after),),
        )

    def _move_file(self, arguments: Mapping[str, Any]) -> EnvironmentOutcome:
        source = _normalize_file(require(arguments, "source_path"))
        destination = _normalize_file(require(arguments, "destination_path"))
        self._require_folder(_parent(destination))
        self._require_destination_available(destination)
        original = self._get(source)
        moved = replace(original, path=destination)
        del self._files[source]
        self._files[destination] = moved
        return EnvironmentOutcome(
            record_dict(moved),
            (
                StateChange("file", source, "moved_from", record_dict(original), None),
                StateChange("file", destination, "moved_to", None, record_dict(moved)),
            ),
        )

    def _delete_file(self, arguments: Mapping[str, Any]) -> EnvironmentOutcome:
        path = _normalize_file(require(arguments, "path"))
        before = record_dict(self._get(path))
        del self._files[path]
        return EnvironmentOutcome(
            {"path": path, "deleted": True},
            (StateChange("file", path, "deleted", before, None),),
        )

    def _create_folder(self, arguments: Mapping[str, Any]) -> EnvironmentOutcome:
        path = _normalize_folder(require(arguments, "path"))
        if path in self._folders:
            raise ToolOperationError("folder_exists", f"folder already exists: {path}")
        self._require_folder(_parent(path))
        self._folders.add(path)
        after = {"path": path}
        return EnvironmentOutcome(
            after,
            (StateChange("folder", path, "created", None, after),),
        )

    def _delete_folder(self, arguments: Mapping[str, Any]) -> EnvironmentOutcome:
        path = _normalize_folder(require(arguments, "path"))
        if path == "/":
            raise ToolOperationError("protected_folder", "root folder cannot be deleted")
        self._require_folder(path)
        recursive = arguments.get("recursive", False)
        if not isinstance(recursive, bool):
            raise TypeError("argument recursive must be bool")
        files = [item for item in self._files if _is_in_folder(item, path, recursive=True)]
        folders = [item for item in self._folders if item != path and _is_descendant(item, path)]
        if (files or folders) and not recursive:
            raise ToolOperationError("folder_not_empty", f"folder is not empty: {path}")
        changes = []
        for file_path in sorted(files):
            changes.append(
                StateChange("file", file_path, "deleted", record_dict(self._files[file_path]), None)
            )
            del self._files[file_path]
        for folder in sorted(folders, reverse=True):
            self._folders.remove(folder)
            changes.append(StateChange("folder", folder, "deleted", {"path": folder}, None))
        self._folders.remove(path)
        changes.append(StateChange("folder", path, "deleted", {"path": path}, None))
        return EnvironmentOutcome(
            {"path": path, "deleted": True, "recursive": recursive},
            tuple(changes),
        )

    def _get(self, path: str) -> StoredFile:
        if path not in self._files:
            raise ToolOperationError("file_not_found", f"file not found: {path}")
        return self._files[path]

    def _require_folder(self, path: str) -> None:
        if path not in self._folders:
            raise ToolOperationError("folder_not_found", f"folder not found: {path}")

    def _require_destination_available(self, path: str) -> None:
        if path in self._files:
            raise ToolOperationError("file_exists", f"destination file already exists: {path}")

    def _add_parent_folders(self, path: str) -> None:
        candidate = PurePosixPath(path)
        self._add_folder_with_parents(str(candidate.parent))

    def _add_folder_with_parents(self, path: str) -> None:
        parent = PurePosixPath(path)
        while True:
            self._folders.add(str(parent))
            if str(parent) == "/":
                break
            parent = parent.parent


def _normalize_file(path: str) -> str:
    candidate = PurePosixPath(path)
    if not candidate.is_absolute() or ".." in candidate.parts or str(candidate) == "/":
        raise ValueError(f"file path must be absolute and traversal-free: {path}")
    return str(candidate)


def _normalize_folder(path: str) -> str:
    candidate = PurePosixPath(path)
    if not candidate.is_absolute() or ".." in candidate.parts:
        raise ValueError(f"folder path must be absolute and traversal-free: {path}")
    return str(candidate)


def _parent(path: str) -> str:
    return str(PurePosixPath(path).parent)


def _is_descendant(path: str, folder: str) -> bool:
    return PurePosixPath(folder) in PurePosixPath(path).parents


def _is_in_folder(path: str, folder: str, *, recursive: bool) -> bool:
    parent = _parent(path)
    return _is_descendant(path, folder) if recursive else parent == folder


FileStorageEnvironment = FileEnvironment
