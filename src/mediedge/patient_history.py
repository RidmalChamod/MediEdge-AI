"""Patient history on two servers: copy, send the changes, check, then switch (Phase 5 task 4, #113, decision 0020).

The old server stays in charge until the switch:
1. copy the whole history when the new AI is warm (copy_of);
2. send every change after that, each with a number (add on the old server, apply on the new one);
3. switch only if the last number and the checksum are the same on both servers (same);
4. if they differ, copy again.

The checksum goes over all changes in their order, so a lost, changed or swapped one gives another checksum. It finds
accidents, not attacks. The content is a stand-in: what the medical AI really stores is not known (0020).

    old = History(); old.add("pulse 92")
    new = copy_of(old)
    new.apply(old.add("pulse 95"))
    same(old, new)                                            # True: the AI may switch
"""
from __future__ import annotations

import hashlib
from typing import NamedTuple


class Change(NamedTuple):
    number: int                                               # 1, 2, 3, ...
    data: str


class History:
    def __init__(self):
        self.changes: list[Change] = []
        self.checksum = ""

    @property
    def number(self) -> int:
        """Number of the last change; 0 = empty."""
        return len(self.changes)

    def add(self, data: str) -> Change:
        """A new change on the server in charge. Returns it, to send to the other server."""
        change = Change(self.number + 1, data)
        self._store(change)
        return change

    def apply(self, change: Change) -> bool:
        """A change from the other server. Only the next number is stored: after a lost change the rest is refused, so
        the last numbers stay different until the history is copied again."""
        if change.number != self.number + 1:
            return False
        self._store(change)
        return True

    def _store(self, change: Change) -> None:
        self.changes.append(change)
        self.checksum = hashlib.sha256(f"{self.checksum}|{change.number}|{change.data}".encode()).hexdigest()


def copy_of(old: History) -> History:
    """The whole history on a new server. The checksum is made again from what arrived, not copied."""
    new = History()
    for change in old.changes:
        new.apply(change)
    return new


def same(old: History, new: History) -> bool:
    return (old.number, old.checksum) == (new.number, new.checksum)
