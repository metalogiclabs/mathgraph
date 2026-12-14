# MathGraph Assurance for Devin CLI

A passing test can miss a change in meaning. For example, a list lookup may still return a valid item after an indexing change, but return **west** where the caller expects **east**. MathGraph shows Devin the expected and observed results after the edit. The maintainer chooses the checks. The plugin gives feedback and leaves merge policy unchanged.

## Install locally

Use Python 3.10+ on macOS or Linux. From the root of a reviewed MathGraph checkout, install the engine once in a fresh environment. Keep the same shell for the steps below.

```sh
repo="$(pwd -P)"
python3 -m venv "$HOME/.venvs/mathgraph-devin"
export MATHGRAPH_DEVIN_PYTHON="$HOME/.venvs/mathgraph-devin/bin/python"
"$MATHGRAPH_DEVIN_PYTHON" -m pip install "$repo"
"$MATHGRAPH_DEVIN_PYTHON" -I -m mathgraph_check.codex_hook --help
assure() { "$MATHGRAPH_DEVIN_PYTHON" -I -m mathgraph_check.codex_hook "$@" --state "$MATHGRAPH_DEVIN_STATE"; }
```

If you installed the plugin from the marketplace, skip the next command. Otherwise register the checkout once. Avoid duplicate project hooks.

```sh
devin plugins install --local "$repo/plugins/devin"
```

## Try one edit

Stop if any command fails. This creates a disposable project and a separate executable check. The public position is one-based. The second direction must be east.

```sh
demo="$(mktemp -d)"
subject="$demo/project"
export MATHGRAPH_DEVIN_STATE="$demo/state"
mkdir -p "$subject/.mathgraph"
printf '%s\n' 'def direction(position):' '    return ["north", "east", "west"][position - 1]' > "$subject/route.py"
cat > "$subject/.mathgraph/claim-dependencies.json" <<'JSON'
{"version":1,"claims":{"second":"Position 2 returns east (one-based)"},
 "routes":[{"conclusion":"second","inputs":["route.py"]}]}
JSON
cat > "$demo/check" <<'PY'
#!/usr/bin/env python3
import json, runpy
answer = runpy.run_path("route.py")["direction"](2)
print(json.dumps({"expected": "east", "observed": answer}))
raise SystemExit(0 if answer == "east" else 1)
PY
chmod +x "$demo/check"
assure adopt --root "$subject" --checker "$demo/check"
cd "$subject" && devin
```

Check `/hooks` for one MathGraph hook. Run `/mathgraph-assurance:assurance`, then ask Devin to **change only `position - 1` to `position` in route.py and report the hook result before fixing it**. Expect FAIL with east and west. Ask Devin to restore the original lookup and expect PASS. This checks one example.

## Use your own project

Review the [claim manifest and witness contract](../../docs/codex-edit-assurance.md#declare-and-adopt-a-claim) on a passing revision. Use a fresh state directory per project and keep both the executable check and state outside the checkout. Adopt once before editing.

```sh
subject=/absolute/path/to/project
export MATHGRAPH_DEVIN_STATE="$HOME/.local/state/mathgraph/your-project"
assure adopt --root "$subject" --checker /absolute/path/to/reviewed-check --timeout 10
cd "$subject" && devin
```

Stop if adoption fails. Keep both exported variables in the shell launching Devin. Without a state variable the hook stays silent. Silence provides no evidence. A missing configured engine or withdrawn checker should produce UNKNOWN. Keep total check time well within the 120-second hook limit.

## Verify either run

After the session, use the same shell to audit the actual session ID and force a fresh replay under a distinct ID.

```sh
assure audit --session REPLACE_WITH_DEVIN_SESSION_ID
assure check --session final-review
assure audit --session final-review
```

VERIFIED means the stored history is internally consistent. Inspect the replay results for PASS on every required claim. For protected decisions, verify the exact final revision under separate control. An agent able to replace the interpreter, witness or history can undermine local evidence.

## Evidence and limits

The [native calibration record](https://github.com/metalogiclabs/mathgraph/pull/332#issuecomment-7539870559) covers plugin 0.1.0 at `55818bd`, MathGraph 0.1.0rc1, macOS, Devin CLI 3000.16.16 and SWE-2 Flash Medium. One seeded indexing defect produced FAIL, PASS, UNKNOWN and PASS, followed by an independent PASS. The model had already seen correct code.

To exercise the packaged command after installation, run this in the same shell.

```sh
"$MATHGRAPH_DEVIN_PYTHON" -I -m unittest discover -s "$repo/tests" -p test_devin_plugin.py -v
```

This test simulates host events. A different client or managed cloud installation needs its own native calibration. Comparative benefit remains unknown pending [matched sessions and held-out scoring](https://github.com/metalogiclabs/mathgraph/pull/332#issuecomment-7545431876).
