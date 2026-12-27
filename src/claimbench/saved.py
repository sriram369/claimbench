"""Results that survive a stop: rows are added one at a time, and the same command continues."""

from __future__ import annotations

import json
import threading
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from claimbench.meter import Meter, StopRun, drop_cut_line, read_rows

Json = dict[str, Any]
# After this many runs in a row fail, something is wrong with the setup, not with one run.
ERRORS_IN_A_ROW = 8


class Rows:
    """Append rows to a file, one whole line at a time."""

    def __init__(self, path: Path) -> None:
        self.rows = read_rows(path)
        self._lock = threading.Lock()
        drop_cut_line(path)
        self._path = path

    def add(self, row: Json) -> None:
        with self._lock, self._path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(row, sort_keys=True) + "\n")
            self.rows.append(row)


def in_parallel(
    items: Sequence[Any],
    work: Callable[[Any], bool],
    jobs: int,
    meter: Meter,
    *,
    failures: int | None = ERRORS_IN_A_ROW,
) -> None:
    """Run ``work`` on every item. Stops cleanly when the meter stops or everything fails.

    ``failures`` in a row stop the work. None is for a list of runs that failed before.
    """

    failed_in_a_row = 0
    lock = threading.Lock()
    stop = threading.Event()

    def one(item: Any) -> None:
        nonlocal failed_in_a_row
        if stop.is_set():
            return
        try:
            worked = work(item)
        except BaseException:
            stop.set()
            raise
        with lock:
            failed_in_a_row = 0 if worked else failed_in_a_row + 1
            if failures and failed_in_a_row >= failures:
                stop.set()

    with ThreadPoolExecutor(max_workers=max(1, jobs)) as pool:
        try:
            for waiting in [pool.submit(one, item) for item in items]:
                waiting.result()
        except KeyboardInterrupt:
            stop.set()
            raise
    if meter.stopped:
        raise StopRun(meter.stopped)
    if failures and failed_in_a_row >= failures:
        raise StopRun(f"{failures} runs in a row failed; see errors.jsonl")


def keep_manifest(
    path: Path, manifest: Json, may_change: Sequence[str] = ("limit_usd", "jobs")
) -> None:
    """Write what this folder's results come from, or refuse if they come from something else.

    Anything besides the plan and versions is a note from the first start, and stays as it was.
    """

    if path.is_file():
        before = json.loads(path.read_text(encoding="utf-8"))
        old, new = (
            {k: v for k, v in m["plan"].items() if k not in may_change} for m in (before, manifest)
        )
        if old != new or before["versions"] != manifest["versions"]:
            raise StopRun(
                f"{path.parent} holds results of a different plan or version. Use a new folder"
            )
        manifest = {**before, "plan": manifest["plan"]}
    path.write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
