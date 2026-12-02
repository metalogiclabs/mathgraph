# Check an adopted claim between Codex edits

The local Codex command hook supplies behavioral evidence after a completed `apply_patch` or Bash tool call. The following model request can see the claim ID, expected and observed values, affected files and any surviving declared evidence routes. This is advisory feedback after an edit. It cannot undo an edit or force the model to repair it.

## Install in a trusted development checkout

Install MathGraph into a dedicated Python 3.10+ environment on Linux or macOS. Use that environment's Python for the commands below. The project supplies a `.mathgraph/claim-dependencies.json` manifest and a trusted executable witness. Choose a private state directory outside the checkout, one per project.

```sh
python -m pip install /path/to/mathgraph
python -m mathgraph_check.codex_hook adopt --root /path/to/project \
  --state /path/to/private-state --checker /path/to/trusted-witness
python -m mathgraph_check.codex_hook install --state /path/to/private-state
```

The checker receives one claim ID as its sole argument and runs in the project root. It writes one JSON object to stdout. A successful comparison such as `{"expected":"east","observed":"east"}` exits zero. A mismatch such as `{"expected":"east","observed":"west"}` exits one. Other exits, invalid output, inconsistent verdicts and the per-check timeout produce `UNKNOWN`. Use `--timeout SECONDS` at adoption to set the per-claim budget. The caller supplies and trusts the executable and the dependencies it loads.

Adoption runs every declared claim, records its passing observation and fingerprints its regular input files. Each claim must have a complete declared route. Include every source, verifier support file, binary or build-identity receipt on which a route depends. The declaration is the scope of the analysis. If checks need to rebuild a native dependency, the witness must build or select the artifact for the current edit.

The install command adds a handler to the project's `.codex/hooks.json`, preserving other handlers. In local Codex, open the trusted project and review the exact generated command with `/hooks`. Then edit normally. Repeating installation with the same configuration retains one entry. The command and state location are specific to this machine. [Codex hook configuration and trust](https://developers.openai.com/codex/hooks)

## What the hook records

- A content change withdraws that file's baseline support. MathGraph applies the same route resolver as its Git comparison. If a sufficient route survives, the response identifies its inputs. If all routes are lost, the hook runs the claim's checker.
- A failed check follows the editing session. Restoring the baseline triggers a new execution of the failed claim. Returning to the original bytes alone cannot report a repair.
- Unchanged files suppress repeated notifications. An indeterminate check can retry on the next matching event. Changing the adopted declaration or the checker requires review and re-adoption. A change detected across the verification window yields `UNKNOWN`.
- The private state contains the adoption and the latest receipt per session. Each receipt identifies its adoption and input fingerprint. It is a local observation for the declared inputs. Runtime configuration, undeclared dependencies, edits that finish and revert between snapshots, and independent writers outside the hook can fall outside this boundary.

The opt-in native transport test is `python tests/codex_native_roundtrip.py` on a disposable runner with a fresh Codex profile. It uses the installed Codex binary, reviews the exact generated hook, makes two real file edits and checks the developer context on successive model requests using a scripted loopback provider. This tests the delivery mechanism without relying on a particular model's repair behavior.
