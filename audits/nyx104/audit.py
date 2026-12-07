"""Join all 104 frozen prompts to reviewed Nyx evidence and explicit residuals.

This does not turn editorial mappings or detector self-tests into whole-family
coverage. Input artifacts are hashed before the review ledger is rendered.
"""
import argparse
from collections import Counter
import csv
import hashlib
import html
import json
from pathlib import Path

CATALOGUE_SHA256 = "f8fad3747ed2360fdf5528861bffb8d7c1188bd77af7ef9abd69a00cdac3144b"
STATUSES = {"UNASSESSED", "BOUNDED", "OBSERVED_LOSS", "COVERAGE_GAP"}
SUBJECT = "7d3253506471a7b9ff58e87fbee50e4a025e0b3f"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_rows(catalogue_path, annotations_path):
    raw = catalogue_path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == CATALOGUE_SHA256, "canonical catalogue changed")
    catalogue = json.loads(raw)
    rows = list(csv.DictReader(annotations_path.open(), delimiter="\t"))
    require([int(r["id"]) for r in rows] == list(range(1, 105)), "need each annotation ID exactly once and in order")
    require([r["id"] for r in catalogue["items"]] == list(range(1, 105)), "canonical IDs differ")
    joined = []
    for prompt, row in zip(catalogue["items"], rows):
        require(row["assessment"] in STATUSES, "unsupported assessment")
        require(row["context"] in {"MISSION", "SOFTWARE", "FORMAL"}, "unsupported applicability context")
        require(all(row.get(k, "").strip() for k in ("facet", "unassessed_residual", "next_check")), "missing explanation or residual")
        evidence = [v for v in row["evidence"].split(",") if v]
        require(row["assessment"] == "UNASSESSED" or evidence, "assessed facet needs concrete evidence")
        joined.append({**prompt, **{k: v for k, v in row.items() if k not in ("id", "evidence")},
                       "evidence_ids": evidence, "full_family_coverage": "UNESTABLISHED"})
    return catalogue, joined


def build(catalogue_path, annotations_path, material):
    catalogue, rows = read_rows(catalogue_path, annotations_path)
    evidence = json.loads((material / "evidence-manifest.json").read_text())
    require(evidence["subject"]["revision"] == SUBJECT, "wrong fork revision")
    refs = {r["id"]: r for r in evidence["entries"]}
    require(len(refs) == len(evidence["entries"]), "duplicate evidence identity")
    checked = {}
    for entry in refs.values():
        for artifact in entry.get("artifacts", []):
            path = (material / artifact["path"]).resolve()
            require(path.is_relative_to(material.resolve()), "artifact path escapes material")
            actual = hashlib.sha256(path.read_bytes()).hexdigest()
            require(actual == artifact["sha256"], "artifact hash differs: " + artifact["path"])
            checked[artifact["path"]] = actual
    for row in rows:
        require(set(row["evidence_ids"]) <= refs.keys(), "unresolved evidence reference")
        if row["assessment"] != "UNASSESSED":
            require(any(refs[e]["scope"] != "CONTROL_LAYER_SELF_TEST" for e in row["evidence_ids"]),
                    "self-test alone cannot establish a Nyx finding")
    result = {"schema": "mathgraph.nyx-104-audit.v1", "status": "COMPLETE_ACCOUNTING_WITH_UNASSESSED_RESIDUALS",
        "subject": evidence["subject"], "catalogue_revision": catalogue["revision"], "catalogue_sha256": CATALOGUE_SHA256,
        "catalogue_source": "https://github.com/metalogiclabs/mathgraph/blob/074ddb7a3c2905ae6f7bd1552f82504436770e0d/integrations/mathgraph-check-github/catalogue-check-v1/catalogue.json",
        "assessment_counts": dict(Counter(r["assessment"] for r in rows)), "accounted_prompts": len(rows),
        "fully_closed_prompt_families": 0, "unassessed_ids": [r["id"] for r in rows if r["assessment"] == "UNASSESSED"],
        "all_rows_have_unassessed_residuals": True, "source_artifacts_sha256": checked,
        "capabilities": evidence["capabilities"], "evidence": evidence["entries"], "findings": evidence["findings"],
        "execution_summary": evidence["execution_summary"], "items": rows,
        "boundary": "Complete accounting of the supplied 104 candidate prompts, not 104 executable detectors. Editorial mappings overlap. Native cases and control-layer tests retain different scopes. Each prompt family remains open beyond its named finite facet."}
    return result


def markdown(result):
    lines = ["# Nyx fork — full 104-prompt assurance audit", "", "All 104 candidate prompts are accounted for. Every row retains an unassessed residual.", "",
             "Subject: `" + result["subject"]["revision"] + "` on `" + result["subject"]["branch"] + "`.", "",
             "| Disposition | Prompt rows |", "| --- | ---: |"]
    lines += [f"| {name} | {count} |" for name, count in result["assessment_counts"].items()]
    lines += ["", "Counts are editorial prompt facets, not independent defects or coverage percentages. Fully closed prompt families: **0**.", "", "## Findings", ""]
    for finding in result["findings"]:
        lines += ["**" + finding["id"] + " — " + finding["title"] + "**", "", finding["observation"], "", "Boundary: " + finding["boundary"], ""]
    lines += ["## What Check and Actions already provide", "", "| Capability | Source/deployment state | Nyx connection or remaining gap |", "| --- | --- | --- |"]
    for c in result["capabilities"]:
        lines.append(f"| {c['name']} | {c['state']} | {c['nyx_connection']} |")
    lines += ["", "## Executed checks", "", "```json", json.dumps(result["execution_summary"], indent=2), "```", "",
              "## All 104 dispositions", "", "| ID | Prompt | Disposition | Evidence | Finite facet | Unassessed residual / next check |", "| --- | --- | --- | --- | --- | --- |"]
    def cell(value):
        return str(value).replace("|", "\\|").replace("\n", " ")
    for row in result["items"]:
        lines.append("| " + " | ".join(map(cell, [f"{row['id']:03}", row["title"], row["assessment"], ", ".join(row["evidence_ids"]) or "None",
            row["facet"], row["unassessed_residual"] + " Next: " + row["next_check"]])) + " |")
    lines += ["", "## Wholly unassessed prompt facets", "", ", ".join(f"{i:03}" for i in result["unassessed_ids"]), "",
              "These rows have no Nyx assessment beyond any explicitly linked background or control-layer material. Residuals also remain on every partially assessed row.", "", "## Evidence register", ""]
    for entry in result["evidence"]:
        lines += [f"### {entry['id']} — {entry['title']}", "", "Scope: " + entry["scope"] + ". " + entry["result"], ""]
        lines += ["- [" + source["label"] + "](" + source["url"] + ")" for source in entry.get("sources", [])]
        lines += ["- `" + a["path"] + "` — SHA-256 `" + a["sha256"] + "`" for a in entry.get("artifacts", [])]
        lines.append("")
    return "\n".join(lines)


def html_report(result):
    esc = html.escape
    cards = "".join(f'<div class="metric"><strong>{n}</strong><span>{esc(k.replace("_", " ").title())}</span></div>' for k, n in result["assessment_counts"].items())
    findings = "".join(f'<article><small>{esc(f["id"])}</small><h3>{esc(f["title"])}</h3><p>{esc(f["observation"])}</p><p class="muted">{esc(f["boundary"])}</p></article>' for f in result["findings"])
    rows = []
    for row in result["items"]:
        refs = " · ".join(f'<a href="#{r}">{r}</a>' for r in row["evidence_ids"]) or "No Nyx evidence connected"
        rows.append(f'''<details class="prompt" data-state="{esc(row['assessment'])}" data-search="{esc((str(row['id'])+' '+row['title']+' '+row['prompt']+' '+row['facet']+' '+row['unassessed_residual']).lower(), quote=True)}">
<summary><b>{row['id']:03}</b><span>{esc(row['title'])}</span><em>{esc(row['assessment'].replace('_',' '))}</em></summary>
<div class="body"><p class="question">{esc(row['prompt'])}</p><dl><dt>Applicability context</dt><dd>{esc(row['context'])}; no blanket inapplicability is inferred from missing material.</dd>
<dt>Checked finite facet</dt><dd>{esc(row['facet'])}</dd><dt>Evidence</dt><dd>{refs}</dd>
<dt>Still unassessed</dt><dd>{esc(row['unassessed_residual'])}</dd><dt>Smallest next check</dt><dd>{esc(row['next_check'])}</dd></dl>
<p class="muted">Candidate prompt. Whole-family coverage: UNESTABLISHED.</p></div></details>''')
    registry = "".join(f'<article id="{e["id"]}"><h3>{e["id"]} · {esc(e["title"])}</h3><p><b>{esc(e["scope"])}</b> · {esc(e["result"])}</p><p>'+" · ".join(f'<a href="{esc(s["url"],quote=True)}">{esc(s["label"])}</a>' for s in e.get("sources",[]))+"</p></article>" for e in result["evidence"])
    capabilities = "".join(f'<tr><td>{esc(c["name"])}</td><td>{esc(c["state"])}</td><td>{esc(c["nyx_connection"])}</td></tr>' for c in result["capabilities"])
    document = '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>MathGraph · Nyx 104-prompt audit</title>
<style>body{margin:0;background:#f3f6f6;color:#193039;font:16px/1.6 system-ui,sans-serif}main{max-width:1120px;margin:0 auto;padding:48px 24px}h1{font-size:clamp(32px,5vw,54px);line-height:1.12;letter-spacing:-.035em;margin:16px 0}h2{margin-top:42px;font-size:25px}small{color:#176b59;font-weight:700;letter-spacing:.08em}a{color:#087460}a:hover{text-decoration-thickness:2px}.lead{font-size:21px;max-width:900px}.muted{color:#536a73;font-size:14px}.metrics{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:30px 0}.metric,article,.prompt{background:white;border:1px solid #d7e1e3;border-radius:9px}.metric{padding:18px}.metric strong{font-size:35px;display:block}.metric span{font-size:13px}.warning{background:#fff4db;border-left:4px solid #be841b;padding:15px 20px}article{padding:20px 24px;margin:12px 0}article h3{margin:4px 0 12px}table{width:100%;border-collapse:collapse;background:white;font-size:14px}td,th{text-align:left;padding:12px;border-bottom:1px solid #d7e1e3;vertical-align:top}.filters{display:flex;gap:12px;position:sticky;top:0;background:#f3f6f6;padding:14px 0;z-index:1}input,select,button{font:inherit;border:1px solid #a5b8be;border-radius:6px;padding:10px 12px;background:white}input{flex:1;min-width:120px}button{cursor:pointer}.prompt{margin:8px 0}summary{display:grid;grid-template-columns:48px 1fr 180px;gap:12px;cursor:pointer;padding:16px}summary b{color:#176b59}summary em{font-style:normal;font-size:12px;align-self:center;color:#48616a}.body{padding:0 24px 20px}.question{border-left:3px solid #d7e1e3;padding-left:15px}dl{display:grid;grid-template-columns:185px 1fr;gap:10px 20px}dt{font-weight:650}dd{margin:0}.prompt[hidden]{display:none}footer{border-top:1px solid #cddadd;margin-top:40px;padding-top:20px;color:#536a73}@media(max-width:700px){.metrics{grid-template-columns:repeat(2,1fr)}summary{grid-template-columns:35px 1fr}summary em{grid-column:2}dl{display:block}dd{margin:0 0 15px}.filters{flex-wrap:wrap}select{max-width:100%}}</style>
<main><small>METALOGIC LABS / MATHGRAPH</small><h1>What Nyx assurance establishes.<br>And what it leaves open.</h1><p class="lead">104 candidate prompts, accounted for individually. Native observations, reusable Check capabilities and missing evidence stay separate.</p>
<p class="muted">Pinned fork: metalogiclabs/nyx · fix/614-parquet-frame-fidelity · '''+SUBJECT+'''</p><div class="metrics">'''+cards+'''</div>
<p class="warning"><b>0 fully closed prompt families.</b> The __CHECKED__ rows with a checked facet do not imply 47 complete detectors or 47 independent findings. Every row retains an explicit residual.</p>
<h2>Consequential observations</h2>'''+findings+'''<h2>What Check and Actions already have</h2><table><thead><tr><th>Capability</th><th>State</th><th>Nyx connection / remaining gap</th></tr></thead><tbody>'''+capabilities+'''</tbody></table>
<h2>All 104 prompts</h2><p>Filter to UNASSESSED to see the __UNASSESSED__ rows without a Nyx assessment. Open any row for its evidence and precise remaining question.</p>
<div class="filters"><input id="search" placeholder="Search ID, concept or residual" aria-label="Search prompts"><select id="state" aria-label="Disposition"><option value="ALL">All dispositions</option>'''+"".join(f'<option>{k}</option>' for k in ("UNASSESSED","BOUNDED","OBSERVED_LOSS","COVERAGE_GAP"))+'''</select><button id="expand">Expand visible</button></div><p id="count" class="muted">104 prompts shown</p><section id="prompts">'''+"".join(rows)+'''</section><h2>Evidence register</h2>'''+registry+'''<footer>Catalogue revision 2026-11-26-r3. Editorial mappings overlap. These finite experiments establish neither mission safety nor independent-team utility. Raw receipts, source pins and the full residual ledger accompany this report.</footer></main>
<script>const rows=[...document.querySelectorAll('.prompt')],search=document.querySelector('#search'),state=document.querySelector('#state');function filter(){let n=0;for(const r of rows){r.hidden=!((state.value==='ALL'||r.dataset.state===state.value)&&r.dataset.search.includes(search.value.toLowerCase()));if(!r.hidden)n++}document.querySelector('#count').textContent=n+' prompts shown'}search.addEventListener('input',filter);state.addEventListener('change',filter);document.querySelector('#expand').onclick=()=>rows.filter(r=>!r.hidden).forEach(r=>r.open=true);</script></html>'''
    unassessed = result["assessment_counts"].get("UNASSESSED", 0)
    return document.replace("__CHECKED__", str(len(result["items"]) - unassessed)).replace("__UNASSESSED__", str(unassessed))


def write_outputs(result, out):
    out.mkdir(parents=True, exist_ok=False)
    (out / "audit.json").write_text(json.dumps(result, indent=2) + "\n")
    (out / "audit.md").write_text(markdown(result))
    (out / "audit.html").write_text(html_report(result))
    fields = ["id", "title", "assessment", "context", "facet", "unassessed_residual", "next_check"]
    for filename, rows in (("all-104.csv", result["items"]), ("unassessed.csv", [r for r in result["items"] if r["assessment"] == "UNASSESSED"])):
        with (out / filename).open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--catalogue", type=Path, required=True)
    p.add_argument("--material", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    result = build(a.catalogue, Path(__file__).with_name("annotations.tsv"), a.material)
    write_outputs(result, a.out)
    print(json.dumps({"status": result["status"], "counts": result["assessment_counts"], "unassessed_ids": result["unassessed_ids"]}))
