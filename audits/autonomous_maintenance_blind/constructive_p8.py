"""P8: obstruction-directed DFA construction; preregistered authored diagnostic.

No reserved task, no independent allocation, no owner-authorized contract.
Input language: binary strings; base representation (length, number of ones).
Learner sees only labeled strings of length <=5; conflicting labels for one
string are rejected, histogram collisions trigger generic DFA search (1..3
states, 0 as start, all transition tuples and accepting masks, lexical order).
First consistent candidate only; no evaluation-driven retuning. Absent base
histograms, malformed input, exhaustion and withdrawn capabilities are UNKNOWN.
Three authored order-dependent regular languages and one parity control. Compare
against separate direct predicates and native CPython re.fullmatch over every
binary string of length <=8. Direct predicates are the informed conventional
control, not an independent operator. Also reconstruct from identical training
data, compare candidate and search charges. Exhaustive finite domain only;
universal correctness, independent acquisition, advantage and natural defects
not claimed. A 4-state counterexample and contradictory labels are refusal
controls. Replay optimized Python, byte-identical receipt required. No NumPy,
production edits, P1-P7 executable reuse or reserved holdout exposure.
"""
import itertools as it
import json
import re
import sys

def require(condition):
    if not condition:
        raise RuntimeError("qualification gate failed")

def words(limit):
    return ["".join(s) for n in range(limit+1) for s in it.product("01", repeat=n)]

def hist(s):
    return len(s), s.count("1")

def run_dfa(machine, s):
    k, transitions, mask = machine
    state = 0
    for ch in s:
        state = transitions[2*state + int(ch)]
    return bool(mask & (1 << state))

def learn(rows):
    labels, groups, witness = {}, {}, None
    for s, y in rows:
        if not isinstance(s, str) or any(c not in "01" for c in s) or type(y) is not bool:
            return "UNKNOWN", None, 0, None
        if s in labels and labels[s] != y:
            return "REJECTED", None, 0, None
        labels[s] = y
        h = hist(s)
        if h in groups and groups[h][1] != y and witness is None:
            witness = [groups[h][0], s]
        groups[h] = (s, y)
    if not labels:
        return "UNKNOWN", None, 0, None
    if witness is None:
        return "BASE", {h:y for h, (_,y) in groups.items()}, 0, None
    charged = 0
    for k in range(1, 4):
        for t in it.product(range(k), repeat=2*k):
            for mask in range(1 << k):
                charged += 1
                m = (k, t, mask)
                if all(run_dfa(m, s) == y for s,y in labels.items()):
                    return "DFA", m, charged, witness
    return "UNKNOWN", None, charged, witness

def evaluate(cap, s, retained=True):
    if not isinstance(s,str) or any(c not in "01" for c in s):
        return None
    kind, machine, _, _ = cap
    if kind == "BASE":
        return machine.get(hist(s))
    if kind == "DFA" and retained:
        return run_dfa(machine, s)
    return None

TASKS = [
    ("monotone", r"0*1*", lambda s: "10" not in s),
    ("no_adjacent_one", r"(?:0|10)*1?", lambda s: "11" not in s),
    ("ends_01", r"[01]*01", lambda s: s.endswith("01")),
    ("even_ones", r"(?:0*10*1)*0*", lambda s: s.count("1") % 2 == 0),
]

def main():
    training, domain = words(5), words(8)
    report = {"schema":1,"python":sys.version.split()[0],"training_per_task":len(training),
              "domain_per_task":len(domain),"tasks":[],"controls":{}}
    for name, pattern, judge in TASKS:
        rows = [(s,judge(s)) for s in training]
        cap = learn(rows)
        reconstructed = learn(list(rows))
        require(cap == reconstructed)
        kind, machine, charged, witness = cap
        require(kind == ("BASE" if name == "even_ones" else "DFA"))
        if witness:
            a,b = witness
            require(hist(a)==hist(b) and judge(a)!=judge(b))
        native = [bool(re.fullmatch(pattern,s)) for s in domain]
        truth = [judge(s) for s in domain]
        inferred = [evaluate(cap,s) for s in domain]
        removed = [evaluate(cap,s,False) for s in domain]
        restored = [evaluate(cap,s) for s in domain]
        require(native == truth and inferred == restored)
        require(all(x is None or x==y for x,y in zip(inferred,truth)))
        require(all(x is None or x==y for x,y in zip(removed,truth)))
        require(removed == ([None]*len(domain) if kind=="DFA" else inferred))
        if kind == "DFA":
            require(inferred == truth)
        report["tasks"].append({"task":name,"kind":kind,"machine":machine if kind=="DFA" else None,
            "collision":witness,"candidates":charged,"reconstruction_candidates":reconstructed[2],
            "native_calls":len(domain),"direct_control_matches":len(domain),
            "supported":sum(x is not None for x in inferred),"unknown":sum(x is None for x in inferred),
            "withdrawn_supported":sum(x is not None for x in removed),
            "restored_supported":sum(x is not None for x in restored),
            "unseen_supported":sum(x is not None and len(s)>5 for s,x in zip(domain,inferred)),
            "new_defects_established":0})
    c = report["controls"]
    c["contradictory_labels"] = learn([("0",True),("0",False)])[0]=="REJECTED"
    c["empty_training"] = learn([])[0]=="UNKNOWN"
    c["malformed_training"] = learn([("2",True)])[0]=="UNKNOWN"
    c["invalid_label"] = learn([("0",1)])[0]=="UNKNOWN"
    c["malformed_evaluation"] = evaluate(learn([("0",True)]),"2") is None
    c["unseen_base_cell"] = evaluate(learn([("0",True)]),"00") is None
    exhausted = learn([(s,s.endswith("010")) for s in training])
    c["three_state_cap_exhaustion"] = exhausted[0]=="UNKNOWN" and exhausted[3] is not None
    report["exhaustion_candidates"] = exhausted[2]
    require(all(c.values()))
    print(json.dumps(report,sort_keys=True,separators=(",",":")))

if __name__ == "__main__":
    main()
