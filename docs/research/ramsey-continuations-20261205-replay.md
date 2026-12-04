# Replaying the finite Ramsey extension pilot

Python dependencies: python-sat==1.9.dev25, networkx==3.7, pytest (tests only).
The experiment was run under Python 3.12.16.

Native dependencies, compiled locally:

- CaDiCaL e4d9bd93af444c6575a908a24da2c4130cb2a1c7 (`./configure --quiet`, `make -j4`).
- drat-trim 2e3b2dc0ecf938addbd779d42877b6ed69d9a985
  (`gcc -D_GNU_SOURCE -std=c99 -O2 drat-trim.c -o drat-trim`).

Download the exact r55_42some.g6 from Brendan McKay's Ramsey data page.
Its SHA256 must be
`067902e853d87b49bcef0d1d4c0e3bbadd238ee18bc65341b079a3ca4780eccb`.
The proof packet includes these original bytes; its source set is not assumed complete.

```sh
python -m pytest -q tests/test_ramsey_extensions.py
python scripts/run_ramsey_continuations.py --corpus /path/r55_42some.g6 --out /path/results --solver /path/cadical --checker /path/drat-trim --workers 4
python scripts/check_ramsey_counterexample.py --corpus /path/r55_42some.g6 --out /path/crosscheck --checker /path/drat-trim
python scripts/explore_ramsey_support_orbits.py --corpus /path/r55_42some.g6 --results /path/results
```

For the two SAT rows (zero-based 41 and 255), the pilot returns a concrete
neighbourhood vector and independently enumerates the two new monochromatic
cliques. The delivered packet also has separately checked at-most-one UNSAT
proofs for both, establishing exact optimum two. Reproduce these by calling
`solve_checked(extension_clauses(decode_graph6(raw_row)), 42, 1, ...)`.

To recheck a retained UNSAT certificate without repeating the search, run
`drat-trim instance.cnf proof.drat`. To re-establish semantic faithfulness,
regenerate the CNF from the exact source row with `bounded_cnf` and compare its
SHA256. The corpus runner cross-checks every bitset encoder against a separate
combinations encoder and the graph6 parser against NetworkX.

The label-invariant support-orbit exploration was added after the frozen
unchanged-label pilot failed. It must remain labelled exploratory. Its exact
isomorphism mappings and literal support checks establish conditional proof
reuse, not a preregistered performance gain or a new Ramsey bound.
