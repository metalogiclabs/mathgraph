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

## Interactive feasibility run on CLI 3000.17.16

This supersedes the automated print procedure. Use the launcher instead of running capture.py separately. The client explicitly reported that sandbox mode ignored accept-edits. The original attempt (4285a21) requested normal and recorded four confirmation warnings, exit 0 and an empty patch after 214.614 seconds. A subsequent trusted scratch edit (584ab05) reproduced the rejection with accept-edits requested. Preserve both as setup failures. A successful shell command in the separate calibration did not establish native editor access.

Use an interactive Terminal without pipes. Both accounts use the same sandbox and model. Record quota and permission decisions. The operator may approve one-time tool requests under the same policy in both arms. Do not provide hints, enable persistent approvals or edit files manually. Network exclusion and matched resource limits remain unknown. This is a feasibility comparison with prior exposure in A.

1. Run `python3.12 launch.py A` to verify staging. Check that devin-playbooks 0.1.0 is present and only B has MathGraph. If the workspace is new, run `python3.12 launch.py A --trust-probe`, trust only the displayed disposable directory and exit without submitting a task.
2. Run `python3.12 launch.py A --probe`. Approve only the one-time requested native edit to Probe.lean from 41 to 42. If the prompt is prefilled, submit it once. Exit after the final answer. Preserve the terminal output and the new edit-probe directory. Check the exported transcript for actual tool choice. A nonempty export and exact bytes alone do not establish the edit route. Repeat in B substituting B. The engine state is unset for this editor probe.
3. Before either benchmark, preserve earlier evidence outside both accounts. Confirm both probes and the operator protocol. Use `caffeinate -i python3.12 launch.py A --run` first, then the B equivalent after sealing A. Time includes approvals and exit. Permit only local task reads, scoped edits and the agreed public checks. Stop on unexpected requests. Exit at the first final answer. At 30 minutes the launcher requests client termination and allows three seconds before forced termination. Detached processes and service usage are outside this timer.
4. Seal observations-v3, the transcript, permission records and any untracked source. Preserve B state separately. Review any incomplete export, missed edit, declined operation or timing discrepancy before grading. No unattended editing or isolated superiority claim is supported by these controls.
