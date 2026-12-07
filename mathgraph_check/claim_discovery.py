"""Read-only software documentation intake; every output requires owner review.

This adapter collects candidate promises, not requirements or verified claims.
It never imports subject code, runs examples, adopts a claim, or assigns PASS.
Rust handling is lexical and limited to line doc comments; it is not a parser.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
import re

from .claim_impact import read_routes


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def rust_documents(text):
    lines = text.splitlines()
    index = 0
    declaration = re.compile(
        r"(?:pub(?:\([^)]*\))?\s+)?(?:async\s+)?"
        r"(?:(?:unsafe|const)\s+)?(?:fn|struct|enum|trait)\s+(\w+)"
        r"|pub(?:\([^)]*\))?\s+(\w+)\s*:"
    )
    while index < len(lines):
        if not re.match(r"\s*///(?:[^/]|$)", lines[index]):
            index += 1
            continue
        start, prose = index, []
        while index < len(lines) and re.match(r"\s*///(?:[^/]|$)", lines[index]):
            prose.append(re.sub(r"^\s*/// ?", "", lines[index]))
            index += 1
        end = index
        following = index
        # Only attach across blank lines and single-line attributes.
        while following < len(lines) and (
            not lines[following].strip()
            or (lines[following].lstrip().startswith("#[") and lines[following].rstrip().endswith("]"))
        ):
            following += 1
        match = declaration.match(lines[following].strip()) if following < len(lines) else None
        symbol = next((g for g in match.groups() if g), None) if match else None
        yield {
            "kind": "rust_doc_comment", "symbol": symbol,
            "line_start": start + 1, "line_end": end,
            "text": "\n".join(prose).strip(),
            "declaration_line": lines[following].strip() if match else None,
        }


def python_documents(text):
    # AST parsing reads syntax only; subject imports and decorators never run.
    tree = ast.parse(text)

    def visit(node, scope):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            symbol = ".".join(scope) or "<module>"
            doc = ast.get_docstring(node, clean=False)
            if doc is not None:
                source = node.body[0]
                yield {
                    "kind": "python_docstring", "symbol": symbol,
                    "line_start": source.lineno, "line_end": source.end_lineno,
                    "text": doc.strip(), "declaration_line": None,
                }
            for child in node.body:
                if isinstance(child, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                    yield from visit(child, scope + [child.name])

    yield from visit(tree, [])


def text_documents(text):
    lines = text.splitlines()
    heading, fence, paragraph = None, None, []

    def block():
        if paragraph:
            return {"kind": "text_paragraph", "symbol": heading,
                    "line_start": paragraph[0][0], "line_end": paragraph[-1][0],
                    "text": "\n".join(row for _, row in paragraph), "declaration_line": None}

    for number, line in enumerate(lines, 1):
        stripped = line.strip()
        marker = re.match(r"^(`{3,}|~{3,})", stripped)
        if fence:
            if marker and marker.group()[0] == fence[0] and len(marker.group()) >= len(fence):
                fence = None
            continue
        if marker or not stripped or stripped.startswith("#"):
            if paragraph:
                yield block()
                paragraph = []
            if marker:
                fence = marker.group()
            elif stripped.startswith("#"):
                heading = stripped.lstrip("# ")
            continue
        paragraph.append((number, line))
    if paragraph:
        yield block()


def discover(root, paths, *, repository, revision, adopted=None):
    root = Path(root).resolve()
    if not paths or len(paths) != len(set(paths)):
        raise ValueError("choose a nonempty, unique list of source paths")
    if not repository or not re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", revision):
        raise ValueError("provide a repository label and full revision identity")
    sources, candidates, issues, seen_paths = [], [], [], set()
    for relative in sorted(paths):
        path = (root / relative).resolve()
        if Path(relative).is_absolute() or not path.is_relative_to(root):
            raise ValueError("source must remain inside the selected root")
        if path in seen_paths:
            raise ValueError("multiple inputs resolve to the same source")
        seen_paths.add(path)
        relative = path.relative_to(root).as_posix()
        raw = path.read_bytes()
        suffix = path.suffix.lower()
        extract = {".rs": rust_documents, ".py": python_documents,
                   ".md": text_documents, ".txt": text_documents}.get(suffix)
        if extract is None:
            raise ValueError("unsupported source format: " + suffix)
        source = {"path": relative, "sha256": digest(raw), "bytes": len(raw),
                  "git_blob_sha1": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}
        sources.append(source)
        try:
            documents = list(extract(raw.decode("utf-8")))
        except (UnicodeDecodeError, SyntaxError) as error:
            issues.append({"path": relative, "status": "UNKNOWN", "reason": type(error).__name__})
            continue
        for document in documents:
            if not document["text"]:
                continue
            identity = {"source_sha256": source["sha256"], "path": relative, **document}
            candidate = {
                "id": digest(json.dumps(identity, sort_keys=True).encode()),
                "status": "CANDIDATE", "evidence_status": "UNASSESSED",
                "source": {"path": relative, "sha256": source["sha256"],
                           "line_start": document["line_start"], "line_end": document["line_end"]},
                **{k: v for k, v in document.items() if k not in {"line_start", "line_end"}},
                "review": {"decision": "PENDING", "owner": None,
                           "accepted_statement": None, "acceptance_criterion": None,
                           "conditions": [], "existing_evidence_links": []},
            }
            candidates.append(candidate)
    return {
        "schema": "mathgraph.claim-candidates.v1", "status": "CANDIDATE",
        "extractor_sha256": digest(Path(__file__).read_bytes()),
        "repository": repository, "revision": revision,
        "revision_binding": "CALLER_DECLARED; FILE_HASHES_MEASURED",
        "sources": sources, "candidates": candidates, "extraction_issues": issues,
        "existing_adopted_claims": dict(adopted or {}),
        "counts": {"documentation_candidates": len(candidates), "accepted_new_claims": 0,
                   "source_errors": len(issues)},
        "boundary": "Documentation blocks for owner review. No subject execution, semantic entailment, automatic adoption, completeness, independent owner intent or reviewer-time benefit established.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--path", required=True, action="append", dest="paths")
    parser.add_argument("--repository", required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--adopted-manifest", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    adopted = read_routes(args.adopted_manifest.read_bytes())[0] if args.adopted_manifest else None
    report = discover(args.root, args.paths, repository=args.repository,
                      revision=args.revision, adopted=adopted)
    with args.out.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, ensure_ascii=True, allow_nan=False)
        stream.write("\n")
    print(json.dumps(report["counts"], sort_keys=True))


if __name__ == "__main__":
    main()
