# MathGraph Assurance for Devin CLI

Version 0.2.0 adds optional paired comparisons and offline replay against independent answers. For example, a list lookup may still return a valid item after an indexing change, but return **west** where the caller expects **east**. MathGraph shows Devin the expected and observed results after the edit. The maintainer chooses the checks. The plugin gives feedback and leaves merge policy unchanged.

## Install locally

Start with a signed-in Devin CLI and Python 3.10+ on macOS or Linux. Use the same MathGraph commit for the plugin and engine. For a marketplace install, use the full sha in the wrapper. From that checkout, install the engine once in a fresh environment. Keep the same shell for the steps below.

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

## Compare two ways to reach the same decision

Install the engine and plugin from the same revision. Add `--compare /absolute/path/pairs.json` to the adoption command. Keep the reviewed plan outside both the checkout and state directory. Its claim must be enrolled.

```json
{"version":2,"claim":"rate","consumer":"Does the displayed result agree with the rule?",
 "pairs":{"display":[["rule",2,3],["display",2,3]]}}
```

The checker also receives `CLAIM --observe-cases`. Read `{"inputs":{"0":["display",2,3],"1":["rule",2,3]}}` on stdin and return exactly the requested IDs, for example `{"observed":{"0":true,"1":false}}`. Supply up to 1,024 pairs and 1,024 distinct inputs. After edits the hook prioritizes new disagreements and shows one compact witness. A CANDIDATE warrants investigation even when the enrolled smoke check passes.

For independent replay, key each observation by its input serialized with Python `json.dumps(input, sort_keys=True, allow_nan=False)`. Use the same keys for expected answers. Run

```sh
"$MATHGRAPH_DEVIN_PYTHON" -I -m mathgraph_check.codex_hook compare --plan pairs.json --before before.json --after after.json --oracle expected.json
```

The command returns 1 for a disagreement or wrong answer, 2 for unavailable or invalid evidence, and 0 for NO_DISTINCTION_FOUND. An oracle must cover all inputs unless you specify `--allow-partial-oracle`. Without an oracle two paths can agree on the wrong answer. Comparison feedback is advisory and does not change the independent claim verdict or the exit code of `check`.

For a dedicated trial, set `MATHGRAPH_DEVIN_WORK_ROOT` to the canonical absolute adopted root for the feedback process only. The hook then requires its process directory to equal that root. If the event omits its working directory, the hook uses the verified root. Explicit out-of-scope events are still ignored. Leave this variable unset for normal project selection.

## Remove or roll back

Run `devin plugins remove mathgraph-assurance`, unset `MATHGRAPH_DEVIN_STATE` and `MATHGRAPH_DEVIN_PYTHON`, and keep the evidence directory for audit. To roll back, install both components from the previous pin in a fresh environment and adopt into a new state directory. Keep old receipts with their original engine.

The plugin version is separate from the Python distribution version. Local checks run project code. Use only trusted projects and checkers. The commands target local Devin CLI. Hook events depend on client version and workspace settings. Cloud behavior and any general improvement in agent accuracy are unverified. No remote service is required by the checker.
