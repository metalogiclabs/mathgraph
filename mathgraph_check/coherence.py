"""Finite coherence checks. A source ruling is a reviewed input, never inferred."""
from dataclasses import dataclass
from itertools import combinations
from typing import Hashable

RULES = ("required", "optional", "forbidden")


@dataclass(frozen=True)
class Source:
    clause: str
    ruling: str  # or 'open' for documented silence/delegation
    owner: str = ""
    choice: str = ""
    reason: str = ""

    def resolve(self):
        if not self.clause.strip():
            return "unresolved"
        local = any((self.owner, self.choice, self.reason))
        if self.ruling in RULES and not local:
            return self.ruling
        if (self.ruling == "open" and self.owner.strip() and self.reason.strip()
                and self.choice in RULES):
            return self.choice
        return "unresolved"


@dataclass(frozen=True)
class Case:
    name: str
    key: Hashable
    actual: bool
    evidence: tuple[Source, ...]


def ruling(case):
    rules = {s.resolve() for s in case.evidence}
    return rules.pop() if len(rules) == 1 else "unresolved"


def check(case):
    if type(case.actual) is not bool:
        raise ValueError("missing observation")
    rule = ruling(case)
    if rule == "unresolved":
        return "unknown"
    if case.actual:
        return "excess" if rule == "forbidden" else "pass"
    return "missing" if rule == "required" else "pass"


def audit(inventory, observations):
    """Reject incomplete runs. Retain a case name for every non-pass."""
    rows = list(observations)
    names = [r.name for r in rows]
    if not names or len(set(names)) != len(names) or set(names) != set(inventory):
        raise ValueError("empty, duplicate or incomplete inventory")
    return {r.name: check(r) for r in rows}


def synthesize(rows):
    """Return a question, a conflicting pair or the least permissive table.

    Keys outside the table have no verdict. A candidate table says nothing
    about implementation feasibility, termination or cost.
    """
    rows = list(rows)
    if not rows:
        raise ValueError("empty domain")
    for r in rows:
        if ruling(r) == "unresolved":
            return "authority", r.name
    for x, y in combinations(rows, 2):
        if x.key == y.key and {ruling(x), ruling(y)} == {"required", "forbidden"}:
            return "distinguish", (x.name, y.name)
    needed = {r.key for r in rows if ruling(r) == "required"}
    return "gate", {r.key: r.key in needed for r in rows}
