"""Minimum fixed-width supplement for a declared finite relation."""
from collections.abc import Hashable, Iterable
from dataclasses import dataclass
from typing import Generic, TypeVar

R = TypeVar("R", bound=Hashable)
A = TypeVar("A", bound=Hashable)


@dataclass(frozen=True)
class Repair(Generic[R, A]):
    """Both parties share the same table. Storage cost excludes the table."""

    answers: dict[R, tuple[A, ...]]

    @classmethod
    def fit(cls, pairs: Iterable[tuple[R, A]]) -> "Repair[R, A]":
        rows: dict[R, dict[A, None]] = {}
        for record, answer in pairs:
            rows.setdefault(record, {})[answer] = None
        return cls({r: tuple(row) for r, row in rows.items()})

    @property
    def bits(self) -> int:
        # Each answer in the largest row needs its own code. Reuse codes
        # between rows since the receiver already has the original record.
        largest = max(map(len, self.answers.values()), default=1)
        return (largest - 1).bit_length()

    def tag(self, record: R, answer: A) -> int:
        return self.answers[record].index(answer)

    def read(self, record: R, tag: int) -> A:
        if tag < 0:
            raise IndexError(tag)
        return self.answers[record][tag]
