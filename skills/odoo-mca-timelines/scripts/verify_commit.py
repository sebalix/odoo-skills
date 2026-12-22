#!/usr/bin/env python3
"""Verify that a commit is element-specific evidence for an MCA timeline.

`git log -S` finds candidates, but a hit can be a usage, help-text or
related-field change. This script checks that the commit diff touches the
module path, removes/changes the old element and adds/changes the new one,
and (for fields/methods with `--model`) that the change is inside a class
for that model.

Usage:
  python3 verify_commit.py \
    --repo /path/to/odoo \
    --commit 7dda6bb92715 \
    --module stock \
    --element-type field \
    --model stock.move.line \
    --old qty_done --new quantity

  # Removal or pure move: omit --new.
  ... --old old_name

  # Cross-module or several paths: repeat --path.
  ... --path addons/stock --path addons/stock_account

Exit codes: 0 = verified, 1 = not element-specific, 2 = invalid input or
git error.

Module paths are probed at addons/<module> and odoo/addons/<module>
(core layout) and at the repository root <module> (OCA layout: modules
live at the repo root).

Add-only limitation: on branch-creation repositories (e.g. fresh OCA
version branches) the old-side file does not exist at sha^, so
old_matches is empty and the verdict can only be "partial" at best.
Add-only commits must be verified manually via the PR title/body and an
old-branch vs new-branch file comparison.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import subprocess
import sys

HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def git(repo: str, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    command = ["git", "-C", repo, *args]
    completed = subprocess.run(command, text=True, capture_output=True)
    if check and completed.returncode:
        raise RuntimeError(
            f"git {' '.join(args)} failed: {completed.stderr.strip()}"
        )
    return completed


def resolve_commit(repo: str, commit: str) -> str:
    return git(repo, "rev-parse", "--verify", f"{commit}^{{commit}}").stdout.strip()


def commit_subject(repo: str, sha: str) -> str:
    return git(repo, "show", "-s", "--format=%s", sha).stdout.strip()


def changed_files(repo: str, sha: str) -> list[str]:
    output = git(repo, "show", "--name-only", "--format=", sha).stdout
    return [line.strip() for line in output.splitlines() if line.strip()]


def detect_module_paths(repo: str, sha: str, module: str) -> list[str]:
    # OCA repositories keep modules at the repository root; core trees
    # use addons/ or odoo/addons/.
    candidates = [f"addons/{module}", f"odoo/addons/{module}", module]
    found = []
    for path in candidates:
        completed = git(
            repo, "ls-tree", "-d", "--name-only", sha, path, check=False
        )
        if completed.returncode == 0 and completed.stdout.strip():
            found.append(path)
    return found or candidates


def is_under(path: str, roots: list[str]) -> bool:
    return any(path == root or path.startswith(root.rstrip("/") + "/") for root in roots)


def extract_strings(node: ast.AST) -> list[str]:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return [node.value]
    if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        result = []
        for element in node.elts:
            result.extend(extract_strings(element))
        return result
    return []


def class_model_names(node: ast.ClassDef) -> tuple[list[str], list[str]]:
    names: list[str] = []
    inherits: list[str] = []
    for statement in node.body:
        if isinstance(statement, ast.Assign):
            targets = statement.targets
            value = statement.value
        elif isinstance(statement, ast.AnnAssign):
            targets = [statement.target]
            value = statement.value
        else:
            continue
        if value is None:
            continue
        for target in targets:
            if not isinstance(target, ast.Name):
                continue
            if target.id == "_name":
                names.extend(extract_strings(value))
            elif target.id == "_inherit":
                inherits.extend(extract_strings(value))
    return names, inherits


def model_ranges_at(
    repo: str, rev: str, path: str, model: str
) -> list[tuple[int, int]] | None:
    completed = git(repo, "show", f"{rev}:{path}", check=False)
    if completed.returncode:
        return None
    try:
        tree = ast.parse(completed.stdout)
    except SyntaxError:
        return None
    ranges = []
    for node in tree.body:
        if not isinstance(node, ast.ClassDef):
            continue
        names, inherits = class_model_names(node)
        if model in names or model in inherits:
            ranges.append((node.lineno, node.end_lineno or node.lineno))
    return ranges


def in_scope(line: int, ranges: list[tuple[int, int]] | None) -> bool:
    if ranges is None:
        return True
    return any(start <= line <= end for start, end in ranges)


def compile_patterns(
    element_type: str, old: str, new: str | None
) -> tuple[re.Pattern, re.Pattern | None]:
    old_esc = re.escape(old)
    if element_type == "field":
        old_re = re.compile(rf"^-\s*{old_esc}\s*=\s*fields\.")
        new_re = (
            re.compile(rf"^\+\s*{re.escape(new)}\s*=\s*fields\.")
            if new
            else None
        )
    elif element_type == "method":
        old_re = re.compile(rf"^-\s*(?:async\s+)?def\s+{old_esc}\s*\(")
        new_re = (
            re.compile(rf"^\+\s*(?:async\s+)?def\s+{re.escape(new)}\s*\(")
            if new
            else None
        )
    elif element_type == "model":
        old_re = re.compile(rf"^-\s*(?:_name|_inherit)\s*=.*\b{old_esc}\b")
        new_re = (
            re.compile(rf"^\+\s*(?:_name|_inherit)\s*=.*\b{re.escape(new)}\b")
            if new
            else None
        )
    elif element_type == "data":
        # XML records use id="..." / ref="..."; CSV rows start with the ID.
        old_re = re.compile(
            rf'^-\s*.*(?:\b(?:id|ref)="{old_esc}"'
            rf'|\b"?{old_esc}"?\s*(?:,|$))'
        )
        new_re = (
            re.compile(
                rf'^\+\s*.*(?:\b(?:id|ref)="{re.escape(new)}"'
                rf'|\b"?{re.escape(new)}"?\s*(?:,|$))'
            )
            if new
            else None
        )
    else:
        raise ValueError(f"unsupported element type: {element_type}")
    return old_re, new_re


def scan_file(
    repo: str,
    sha: str,
    path: str,
    old_re: re.Pattern,
    new_re: re.Pattern | None,
    model: str | None,
) -> tuple[list[dict], list[dict], bool]:
    diff = git(
        repo, "show", "--format=", "--unified=0", sha, "--", path
    ).stdout
    old_ranges = None
    new_ranges = None
    if model:
        old_ranges = model_ranges_at(repo, f"{sha}^", path, model) or []
        new_ranges = model_ranges_at(repo, sha, path, model) or []
        # The file does not define the model in either revision: skip it
        # instead of falling back to file-wide matching.
        if not old_ranges and not new_ranges:
            return [], [], False
    model_found = bool(old_ranges) or bool(new_ranges)

    old_matches = []
    new_matches = []
    old_line = 0
    new_line = 0
    for line in diff.splitlines():
        hunk = HUNK_RE.match(line)
        if hunk:
            old_line = int(hunk.group(1))
            new_line = int(hunk.group(3))
            continue
        if line.startswith("---") or line.startswith("+++"):
            continue
        if line.startswith("-"):
            if old_re.match(line) and in_scope(old_line, old_ranges):
                old_matches.append(
                    {"file": path, "line": old_line, "text": line}
                )
            old_line += 1
        elif line.startswith("+"):
            if (
                new_re is not None
                and new_re.match(line)
                and in_scope(new_line, new_ranges)
            ):
                new_matches.append(
                    {"file": path, "line": new_line, "text": line}
                )
            new_line += 1
        elif line.startswith(" "):
            old_line += 1
            new_line += 1
    return old_matches, new_matches, model_found


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Verify that a commit diff removes/renames the old MCA element "
            "and adds/changes the new one."
        )
    )
    parser.add_argument("--repo", required=True, help="Odoo/OCA git checkout")
    parser.add_argument("--commit", required=True, help="commit SHA or revision")
    parser.add_argument("--module", required=True, help="technical module name")
    parser.add_argument(
        "--element-type",
        required=True,
        choices=["field", "method", "model", "data"],
    )
    parser.add_argument(
        "--model",
        help="model name for fields/methods; scopes matches to its class",
    )
    parser.add_argument("--old", required=True, help="source element name")
    parser.add_argument(
        "--new",
        help="target element name; omit for a removal or pure move",
    )
    parser.add_argument(
        "--path",
        action="append",
        default=[],
        help="module path or file to inspect (repeatable); auto-detected by default",
    )
    parser.add_argument("--out", help="optional JSON output file")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        sha = resolve_commit(args.repo, args.commit)
        subject = commit_subject(args.repo, sha)
        files = changed_files(args.repo, sha)
        paths = args.path or detect_module_paths(args.repo, sha, args.module)
        touched = sorted(path for path in files if is_under(path, paths))
        old_re, new_re = compile_patterns(args.element_type, args.old, args.new)

        warnings = []
        if args.element_type in {"field", "method"} and not args.model:
            warnings.append(
                "no --model given: matches are file-scoped, not model-scoped"
            )

        old_matches = []
        new_matches = []
        model_found = False
        scoped_model = (
            args.model if args.element_type in {"field", "method"} else None
        )
        for path in touched:
            file_old, file_new, file_model_found = scan_file(
                args.repo,
                sha,
                path,
                old_re,
                new_re,
                scoped_model,
            )
            old_matches.extend(file_old)
            new_matches.extend(file_new)
            model_found = model_found or file_model_found

        if scoped_model and touched and not model_found:
            warnings.append(
                f"model {scoped_model} not found in the touched files; "
                "inspect manually"
            )

        old_removed = bool(old_matches)
        new_added = bool(new_matches) if args.new else None

        if not touched:
            verdict = "unrelated"
        elif old_removed and (new_added is None or new_added):
            verdict = "ok"
        elif old_removed or new_added:
            verdict = "partial"
        else:
            verdict = "wrong_commit"

        if args.new is None:
            warnings.append(
                "no --new given: only the old element removal was checked"
            )
        if args.element_type in {"field", "method", "model"} and not any(
            path.endswith(".py") for path in touched
        ):
            warnings.append("no Python file under the module path was changed")
        if args.element_type == "data" and not any(
            path.endswith((".xml", ".csv")) for path in touched
        ):
            warnings.append("no XML/CSV file under the module path was changed")
        if verdict == "wrong_commit":
            warnings.append(
                "the commit does not remove the old element; it is not "
                "rename evidence"
            )
        elif verdict == "partial":
            warnings.append(
                "only one side of the element change was found in the diff"
            )
        elif verdict == "unrelated":
            warnings.append("the commit does not touch the module path")

        result = {
            "repo": os.path.abspath(args.repo),
            "commit": sha,
            "subject": subject,
            "module": args.module,
            "element_type": args.element_type,
            "model": args.model,
            "old": args.old,
            "new": args.new,
            "paths": paths,
            "files_touched": touched,
            "old_removed": old_removed,
            "new_added": new_added,
            "verdict": verdict,
            "warnings": warnings,
            "matches": {
                "old": old_matches,
                "new": new_matches,
            },
        }

        rendered = json.dumps(result, indent=1)
        if args.out:
            with open(args.out, "w", encoding="utf-8") as handle:
                handle.write(rendered + "\n")
            print(f"written {args.out}", file=sys.stderr)
        else:
            print(rendered)
        print(f"{verdict}: {subject}", file=sys.stderr)
        return 0 if verdict == "ok" else 1
    except (RuntimeError, ValueError, OSError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
