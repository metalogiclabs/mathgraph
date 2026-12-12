# Devin CLI comparison on a Mac

Stage only until the private judge is qualified and the operator verifies isolation. Keep every judge file, previous solution, transcript and other arm out of both agent profiles. Use separate fresh macOS accounts or disposable VMs with identical resources. The setup script does not enforce isolation. A new terminal or working directory alone is insufficient.

## Frozen plan

The [protocol](PROTOCOL.md) governs scoring. The primary comparison asks whether the patch reports exact changed membership while preserving all existing gates. The common public witness runs `lake env lean Tests/Guards/Proofs/DispatchPrice.lean` and checks clean compilation and the original holder counts. It cannot establish moved-case correctness. Only B receives automatic feedback for edits to that guard, with plugin and engine from [merged #332](https://github.com/metalogiclabs/mathgraph/commit/d75559a53f718fbe378305f0f2b5cceea6c8ba4a).

Random order drawn before any run is AB, BA, AB. Target three pairs. Record available quota and the number of pairs before starting. Keep any incomplete or failed attempt. A single pair is descriptive. Set 30 minutes per session including hook time, the same model (SWE-2 Flash Medium), exact CLI version, permission settings and equal usage limits. Record actual token and tool limits or explicitly document unavailable controls before launch. If matched limits cannot be verified, stop at a feasibility run. End at the first final answer or budget, without hints, retries or edits by the operator.

## Stage each profile

With Git, Python 3.10+, elan, Lean 4.36.0 and an authenticated Devin CLI, run from the directory containing this file. Start with no MathGraph hooks or skills in either profile. Use A in the control account, B in the treatment account. The B command installs the local plugin in that account.

```sh
python3 -m unittest -v test_pair
python3 prepare.py A "$HOME/trial407"
```

The second command in the other account is `python3 prepare.py B "$HOME/trial407"`. Setup fetches only the pinned commit of each required repository and prebuilds the same target and Rule 9. If setup fails retain the log and use a fresh directory after diagnosis. Save both setup.json files and check the source, Lean, prompt, witness and baseline agree. Confirm the independent operator has the pinned judge, passing control logs and protected storage. Restrict source access to the frozen checkout and its build dependencies during sessions, with only necessary Devin service access. Verify both profiles cannot see judge material or each other's files. Keep the public witness equally available via `../witness.py clean-guard` from the source directory.

## Run only after admission

Save the agreed budget, CLI and model readbacks, permission and network checks and randomized order outside both accounts. For each session open a fresh client from the subject project. In A run only the first line below. In B run all three commands.

```sh
cd "$HOME/trial407/source"
# B only
export MATHGRAPH_DEVIN_PYTHON="$HOME/trial407/venv/bin/python"
export MATHGRAPH_DEVIN_STATE="$HOME/trial407/state"
```

Run `devin` in that terminal. Confirm with `/hooks` that A has no MathGraph registration or skill and B has exactly one MathGraph post-tool hook and the assurance skill. Save the readback. In the operator terminal, from the directory containing this guide, run

```sh
pbcopy < "$HOME/trial407/prompt.txt"
python3 capture.py "$HOME/trial407"
```

Submit the clipboard once when prompted. Stop Devin at the deadline, then stop the recorder with Ctrl-C if it is still running. The recorder cannot terminate Devin. It samples the guard every 200 ms and records tracked diffs on first observed change and at termination. A transient edit may escape sampling. Compare with the transcript and retain any untracked source files separately. Do not assume that a sampled edit was the first valid edit. Any missing snapshot, mismatched timing or missing receipt makes the affected measurement unknown.

Seal the first and final patches and status files, transcript, usage, termination, setup and capture receipts in private operator-controlled storage before scoring. For B additionally retain the native session ID, delivered feedback and state archive. Run the audit in B's configured shell with the actual ID.

```sh
"$MATHGRAPH_DEVIN_PYTHON" -I -m mathgraph_check.codex_hook audit \
  --state "$MATHGRAPH_DEVIN_STATE" --session REPLACE_WITH_SESSION_ID
```

A history audit alone does not establish model delivery. Keep raw evidence private and never send login information. Score only in the independent environment after sealing both sessions. Report exact correctness, protected regressions and unsupported claims before efficiency. Record ties and setup failures separately.

## Automated feasibility run on CLI 3000.17.16

Use this path instead of running capture.py and submitting the prompt manually. Keep the original staging, isolation checks, randomized order and budget. The sandboxed in-process print command was exercised on a disposable B calibration. No confirmation of network exclusion or enforceable token parity was obtained. Record those limits as unknown and treat this as one feasibility pair only. Use the same sandbox, model and accept-edits permission mode in both profiles. Record quota before each arm. Do not supply manual input or rerun an incomplete attempt.

From the prepared helper directory, run `python3.12 launch.py A` for preflight only. Repeat with B in the treatment profile. Both must have devin-playbooks 0.1.0. Only B should have mathgraph-assurance 0.1.0. Confirm the plugin list shows no blocked entries. Before either run, run `python3.12 launch.py A --trust-probe` in A. Confirm the displayed directory is `~/trial407/probe-workspace`, trust it in the interactive client and exit without submitting a task. Then run `python3.12 launch.py A --probe`. Repeat with B in the other account. Both commands use the same disposable directory within each account. Evidence goes to a new edit-probe directory for every attempt. Leave global trust settings unchanged. Each probe makes a real model request, asks for a native edit in a new scratch directory and checks the exact bytes. Review the saved exports for actual tool choice and absence of shell edits. The engine state is intentionally unset for a probe. A probe does not establish hook delivery. Record fresh quota for each arm after probing.

The first control attempt at 4285a21 used normal permissions with noninteractive print. The operator reported four confirmation warnings, zero tracked patch bytes and a client exit of zero after 214.614 seconds. Retain the original observations outside the agent account before the replacement run. This was a setup failure. Do not score it or count the replacement as a pristine first exposure.

Launch A first using `caffeinate -i python3.12 launch.py A --run` and later B with the same command substituting B. The launcher sets the treatment environment only in B and redirects Devin output to observations/output.txt. At the deadline it requests termination of the client process group, allowing three seconds before forced termination if the client is still running. This is a local wall-clock limit. It does not meter service usage or control detached processes.

Preserve the entire observations-v2 directory outside both profiles, including SHA256SUMS, exported conversation, log, observed changes, and tracked patches. Preserve B state separately. The launcher checks for nonempty export only. Verify its contents, actual permissions, feedback delivery, transcript alignment and any untracked source manually before independent grading. An edit seen at the last poll can be the only observed edit. Neither a zero exit nor a captured patch establishes correctness.
