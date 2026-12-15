"""Replay finite, independently specified cases through an adopted witness."""

import json
import subprocess


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate JSON key: " + key)
        obj[key] = value
    return obj


def parse(text):
    if isinstance(text, bytes):
        text = text.decode("utf-8")
    value = json.loads(text, object_pairs_hook=unique_object)
    # Validate the finite JSON value domain, including nested values.
    json.dumps(value, allow_nan=False)
    return value


def stderr_tail(raw):
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8", errors="replace")
    return raw.strip()[-600:]


def load(path, labels):
    doc = parse(path.read_text(encoding="utf-8"))
    if (
        not isinstance(doc, dict)
        or set(doc) != {"version", "claims"}
        or type(doc["version"]) is not int
        or doc["version"] != 1
    ):
        raise ValueError("expected a version 1 casebook with a claims object")
    claims = doc["claims"]
    if not isinstance(claims, dict) or not claims or not claims.keys() <= labels.keys():
        raise ValueError("casebook must name adopted claims")
    for claim, cases in claims.items():
        if not isinstance(cases, dict) or not cases:
            raise ValueError("expected named cases for " + claim)
        for name, case in cases.items():
            if (
                not name.strip()
                or not isinstance(case, dict)
                or set(case) != {"input", "expected"}
            ):
                raise ValueError("each named case needs an input and an expected value")
    return claims


def measure(root, checker, claim, inputs, timeout):
    run = subprocess.run(
        [str(checker), claim, "--observe-cases"],
        cwd=root,
        input=json.dumps({"inputs": inputs}, allow_nan=False).encode("utf-8"),
        capture_output=True,
        timeout=timeout,
        check=False,
    )
    if run.returncode:
        detail = stderr_tail(run.stderr)
        raise ValueError(
            f"observer exited {run.returncode}" + (" — " + detail if detail else "")
        )
    data = parse(run.stdout)
    if not isinstance(data, dict) or set(data) != {"observed"}:
        raise ValueError("expected an object containing observed values")
    actual = data["observed"]
    if not isinstance(actual, dict) or actual.keys() != inputs.keys():
        raise ValueError("observer must return exactly the requested case IDs")
    return actual


def observe(root, checker, claim, cases, timeout):
    inputs = {name: case["input"] for name, case in cases.items()}
    report = {"total": len(inputs)}
    try:
        actual = measure(root, checker, claim, inputs, timeout)
        failures = {}
        for name, case in cases.items():
            if json.dumps(actual[name], sort_keys=True) != json.dumps(
                case["expected"], sort_keys=True
            ):
                failures[name] = {**case, "observed": actual[name]}
        return {
            **report,
            "status": "FAIL" if failures else "PASS",
            "passed": len(inputs) - len(failures),
            "failures": failures,
        }
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        return {**report, "status": "UNKNOWN", "reason": str(exc)[:850]}


def needs_retry(outcome):
    return "UNKNOWN" in (
        outcome["status"], outcome.get("checker_status"), outcome.get("casebook", {}).get("status")
    )


def combine(primary, additional):
    statuses = {primary["status"], additional["status"]}
    status = (
        "FAIL" if "FAIL" in statuses else "UNKNOWN" if "UNKNOWN" in statuses else "PASS"
    )
    return {
        **primary,
        "status": status,
        "checker_status": primary["status"],
        "casebook": additional,
    }
