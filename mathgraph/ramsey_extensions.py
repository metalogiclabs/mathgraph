"""Finite one-vertex Ramsey extension experiments and exact obstruction reuse.

A source catalogue is not presumed complete. A timeout is UNKNOWN. The public
search below uses ordinary SAT machinery; MathGraph records independently
checked support and restricts reuse to implications justified by that support.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import json
import subprocess
import time


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def decode_graph6(raw: bytes) -> tuple[int, ...]:
    raw = raw.strip().removeprefix(b">>graph6<<")
    if not raw or not 63 <= raw[0] <= 125:
        raise ValueError("Only simple graph6 graphs with at most 62 vertices")
    n = raw[0] - 63
    bits = n * (n - 1) // 2
    if len(raw) != 1 + (bits + 5) // 6 or any(not 63 <= x <= 126 for x in raw[1:]):
        raise ValueError("Invalid graph6 length or payload")
    rows = [0] * n
    index = 0
    for v in range(n):
        for u in range(v):
            if (raw[1 + index // 6] - 63) >> (5 - index % 6) & 1:
                rows[u] |= 1 << v
                rows[v] |= 1 << u
            index += 1
    if bits % 6 and (raw[-1] - 63) & ((1 << (6 - bits % 6)) - 1):
        raise ValueError("Nonzero graph6 padding")
    return tuple(rows)


def clique_masks(rows: tuple[int, ...], size: int) -> tuple[int, ...]:
    if size < 1:
        raise ValueError("Clique size must be positive")
    out: list[int] = []

    def visit(candidates: int, need: int, chosen: int) -> None:
        if need == 0:
            out.append(chosen)
            return
        while candidates.bit_count() >= need:
            bit = candidates & -candidates
            candidates ^= bit
            visit(candidates & rows[bit.bit_length() - 1], need - 1, chosen | bit)

    visit((1 << len(rows)) - 1, size, 0)
    return tuple(sorted(out))


def complement(rows: tuple[int, ...]) -> tuple[int, ...]:
    full = (1 << len(rows)) - 1
    return tuple(full ^ row ^ (1 << v) for v, row in enumerate(rows))


def extension_clauses(rows: tuple[int, ...], red: int = 5, blue: int = 5) -> tuple[tuple[int, ...], ...]:
    """x_v means the new vertex has a red edge to v.

    Each red (red-1)-clique forbids all its new edges being red. A blue
    (blue-1)-clique similarly forbids all its new edges being blue.
    """
    clauses = []
    for sign, graph, size in ((-1, rows, red - 1), (1, complement(rows), blue - 1)):
        for mask in clique_masks(graph, size):
            clauses.append(tuple(sign * (v + 1) for v in range(len(rows)) if mask >> v & 1))
    return tuple(sorted(clauses))


def reference_clauses(rows: tuple[int, ...], red: int = 5, blue: int = 5) -> tuple[tuple[int, ...], ...]:
    """Independent combination-based encoder, used to audit the bitset encoder."""
    clauses = []
    for size, edge_value, sign in ((red - 1, True, -1), (blue - 1, False, 1)):
        for vs in combinations(range(len(rows)), size):
            if all(bool(rows[u] >> v & 1) == edge_value for u, v in combinations(vs, 2)):
                clauses.append(tuple(sign * (v + 1) for v in vs))
    return tuple(sorted(clauses))


def defect(clauses: tuple[tuple[int, ...], ...], red_neighbours: int) -> int:
    return sum(not any(bool(red_neighbours >> (abs(lit) - 1) & 1) == (lit > 0) for lit in c) for c in clauses)


def reference_defects(rows: tuple[int, ...], red_neighbours: int, red: int = 5, blue: int = 5) -> list[dict]:
    """Count the actual newly created monochromatic cliques, without CNF."""
    out = []
    n = len(rows)
    for size, edge_value, color in ((red - 1, True, "red"), (blue - 1, False, "blue")):
        eligible = [v for v in range(n) if bool(red_neighbours >> v & 1) == edge_value]
        for vs in combinations(eligible, size):
            if all(bool(rows[u] >> v & 1) == edge_value for u, v in combinations(vs, 2)):
                out.append({"color": color, "vertices": [*vs, n]})
    return out


def bounded_cnf(clauses: tuple[tuple[int, ...], ...], n: int, bound: int) -> list[list[int]]:
    from pysat.card import CardEnc, EncType

    if bound < 0:
        return [[]]
    if bound >= len(clauses):
        return []
    if bound == 0:
        return [list(c) for c in clauses]
    selectors = list(range(n + 1, n + 1 + len(clauses)))
    cnf = [list(c) + [s] for c, s in zip(clauses, selectors)]
    cnf.extend(CardEnc.atmost(selectors, bound=bound, top_id=selectors[-1], encoding=EncType.seqcounter).clauses)
    return cnf


def write_dimacs(path: Path, clauses: list[list[int]]) -> None:
    top = max((abs(v) for c in clauses for v in c), default=0)
    path.write_text(f"p cnf {top} {len(clauses)}\n" + "".join(" ".join(map(str, c)) + " 0\n" for c in clauses))


def solve_checked(clauses: tuple[tuple[int, ...], ...], n: int, bound: int,
                  directory: Path, solver: str, checker: str, timeout: float = 20) -> dict:
    directory.mkdir(parents=True, exist_ok=True)
    cnf = bounded_cnf(clauses, n, bound)
    cnf_path, proof = directory / "instance.cnf", directory / "proof.drat"
    write_dimacs(cnf_path, cnf)
    started = time.perf_counter()
    result = {"status": "UNKNOWN", "bound": bound, "clause_count": len(clauses)}
    try:
        proc = subprocess.run([solver, "--no-binary", str(cnf_path), str(proof)], capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        result.update(reason="solver_timeout", elapsed_s=time.perf_counter() - started)
        return result
    (directory / "solver.log").write_bytes(proc.stdout + proc.stderr)
    result["solve_s"] = time.perf_counter() - started
    if proc.returncode == 10:
        model = [int(x) for line in proc.stdout.decode().splitlines() if line.startswith("v ") for x in line[2:].split() if int(x)]
        assignment = {abs(x): x > 0 for x in model}
        red_neighbours = sum(1 << v for v in range(n) if assignment.get(v + 1, False))
        # A SAT result is accepted only after evaluating the original clauses.
        count = defect(clauses, red_neighbours)
        if count <= bound:
            result.update(status="SAT_CHECKED", red_neighbours=red_neighbours, defect=count)
        else:
            result["reason"] = "invalid_model"
    elif proc.returncode == 20:
        try:
            checked = subprocess.run([checker, str(cnf_path), str(proof), "-c", str(directory / "core.cnf")], capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            result.update(reason="checker_timeout", elapsed_s=time.perf_counter() - started)
            return result
        (directory / "checker.log").write_bytes(checked.stdout + checked.stderr)
        if checked.returncode == 0 and b"s VERIFIED" in checked.stdout:
            result.update(status="UNSAT_CHECKED", proof_sha256=digest(proof), cnf_sha256=digest(cnf_path))
            core_lines = (directory / "core.cnf").read_text().splitlines()
            # drat-trim may reorder literals within an original input clause.
            core = {frozenset(int(v) for v in line.split()[:-1]) for line in core_lines if line and line[0] not in "pc"}
            if bound == 0:
                support = [c for c in clauses if frozenset(c) in core]
            else:
                support = [c for i, c in enumerate(clauses) if frozenset(tuple(c) + (n + 1 + i,)) in core]
            result["support"] = support
        else:
            result["reason"] = "proof_rejected"
    else:
        result["reason"] = f"solver_exit_{proc.returncode}"
    result["elapsed_s"] = time.perf_counter() - started
    return result


@dataclass(frozen=True)
class Obstruction:
    """A checked finite statement: every assignment violates > bound clauses."""
    support: frozenset[tuple[int, ...]]
    bound: int
    source_id: str
    proof_sha256: str
    checked: bool

    def applies(self, target: tuple[tuple[int, ...], ...], bound: int) -> bool:
        # No inference from an unchecked record, a timeout, or a missing support.
        return self.checked and bool(self.support) and bound <= self.bound and self.support.issubset(target)


def mathgraph_manifest(result: dict, graph_hash: str, row: int, contract_hash: str, source_url: str) -> dict:
    from mathgraph.certificates import TerminalForm
    from mathgraph.evidence_manifest import EvidenceManifest

    if result["status"] != "UNSAT_CHECKED":
        raise ValueError("Only checked UNSAT admits a finite obstruction manifest")
    manifest = EvidenceManifest(
        claim_id=f"ramsey-extension-{graph_hash}-defect-gt-{result['bound']}",
        terminal_form=TerminalForm.NAMED_OBSTRUCTION,
        evidence_type="DRAT_CHECKED_FINITE_CNF_OBSTRUCTION",
        verifier_boundary="CaDiCaL output independently checked by drat-trim; finite one-vertex extension only",
        artifact_hashes=(result["cnf_sha256"], result["proof_sha256"]),
        command_contract_hash=contract_hash,
        claim_data={"source_row_zero_based": row, "graph_sha256": graph_hash, "defect_strictly_greater_than": result["bound"], "catalogue_completeness_assumed": False},
        obstruction_id=f"extension-defect-gt-{result['bound']}",
        provenance=(source_url,),
        replay_instructions=("Regenerate the row's bounded extension CNF, compare its SHA256, then run drat-trim instance.cnf proof.drat",),
    )
    return manifest.to_dict()
