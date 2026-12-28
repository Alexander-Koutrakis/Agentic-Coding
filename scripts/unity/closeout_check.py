"""Closeout check: what a finished feature would leave on main besides the feature itself.

    closeout_check.py --project P --list                 before the removal: every candidate, and stray changes
    closeout_check.py --project P [--keep GLOB ...]      after it: FAIL while something is left
    ... --from REV --to REV                              a feature already on main: its merge's first parent, the merge

Looks only at what the branch added since the merge-base with main (or at what FROM..TO added and is still there):
- tests: .cs files and .asmdef of test assemblies, anything under a Tests/ folder
- harness: sweeps, probes, benchmarks, recorders, perf scenes, files in a Profiling/ or Perf/ folder; and an
  existing file in such a folder that the feature changed
- hooks: lines in runtime code that exist for tests (InternalsVisibleTo a test assembly, ...ForTest, "test only")
- docs: docs/features/<feature>/ and its task cards; links to them that name no commit or tag
Tests that were on main before are not listed. --keep takes repo-relative globs ("*" one folder, "**" any depth).
Stray changes (--list only) are changed files that no card of the feature allows; without cards, the changed
scenes, prefabs, materials, assets and settings. The feature is the branch name after "feature/", or --feature; on
another branch the cards are the ones whose header names that branch.

Finds candidates by name and place. Whether a member lost its last caller is for the agent (find_refs.py).
Exit codes: 0 PASS or listed, 1 leftovers, 2 usage or environment error.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

from changed_files import IGNORED_PREFIXES, Change, _parse_name_status, changed_files, git, merge_base, read_at, repo_root
from gate_common import DEFAULT_BASE, GateError, current_branch, exit_with, finish, parser, resolve_project
from scope_check import CardError, Scope, parse_card
from unity_assemblies import Assemblies

GATE = "closeout"
HARNESS_FOLDERS = {"Profiling", "Perf"}
HARNESS_CS = re.compile(r"(Sweep|Probe|Bench|Benchmark|Recorder|Harness)s?\.cs$")
HARNESS_SCENE = re.compile(r"(Perf|Sweep|Bench|Profil|Test)[^/]*\.unity$")
HOOK = re.compile(r'InternalsVisibleTo\s*\(\s*"[^"]*Tests?\b|\w+ForTests?\b|\bUNITY_INCLUDE_TESTS\b|\btests?[- ]only\b', re.I)
UNITY_CONTENT = (".unity", ".prefab", ".mat", ".asset", ".controller", ".anim")
LINK_FILES = ("*.md", "*.cs", "*.shader", "*.hlsl", "*.compute")
ARCHIVED = re.compile(r"\b(commit|tag)\b", re.I)


def feature_changes(repo: Path, base: str, to: str | None) -> list[Change]:
    """Added and modified files that still exist, compared with base."""
    if to:
        changes = _parse_name_status(git(repo, "diff", "--name-status", "-z", "-M", base, to))
    else:
        changes = changed_files(repo, base)
    return [c for c in changes
            if c.status != "D" and not c.path.startswith(IGNORED_PREFIXES) and (repo / c.path).is_file()]


def is_test_file(repo: Path, assemblies: Assemblies, path: str) -> bool:
    if not path.startswith(f"{assemblies.assets}/") or path.endswith(".meta"):
        return False
    if "Tests" in path.split("/")[:-1] or assemblies.is_test(path):
        return True
    if not path.endswith(".asmdef"):
        return False
    text = (repo / path).read_text(encoding="utf-8", errors="replace")
    return Assemblies._is_test_asmdef(Assemblies._parse(text))


def is_harness_file(assets: str, path: str) -> bool:
    if not path.startswith(f"{assets}/") or path.endswith(".meta"):
        return False
    return bool(HARNESS_FOLDERS & set(path.split("/")[:-1]) or HARNESS_CS.search(path) or HARNESS_SCENE.search(path))


def new_hooks(repo: Path, base: str, change: Change) -> list[str]:
    before = {line.strip() for line in (read_at(repo, base, change.old_path or change.path) or "").splitlines()}
    lines = (repo / change.path).read_text(encoding="utf-8", errors="replace").splitlines()
    return [f"{change.path}:{n}: {line.strip()[:120]}" for n, line in enumerate(lines, 1)
            if HOOK.search(line) and line.strip() not in before]


def cards_naming(repo: Path, names: list[str]) -> list[str]:
    """Task cards whose header (above the first section) holds one of the names: a branch or a docs folder."""
    named = re.compile(rf"(?:{'|'.join(map(re.escape, names))})(?![\w-])")
    folder = repo / "docs" / "tasks"
    cards = sorted(folder.glob("*.md")) if folder.is_dir() else []
    return [c.relative_to(repo).as_posix() for c in cards
            if named.search(re.split(r"^## ", c.read_text(encoding="utf-8", errors="replace"), maxsplit=1, flags=re.M)[0])]


def open_links(repo: Path, feature: str | None, docs: list[str], cards: list[str], commits: str) -> list[str]:
    """Lines that point at the feature's docs or cards and do not say in which commit or tag to find them.

    Cards the feature's commits added are looked for too, so a link is still found once its card is deleted.
    """
    added = git(repo, "log", "--diff-filter=A", "--name-only", "--format=", "-z", commits, "--", "docs/tasks/")
    names = {c.strip().rsplit("/", 1)[1] for c in [*cards, *added.split("\0")] if c.strip().endswith(".md")}
    folder = f"docs/features/{feature}" if feature else None
    patterns = [*([folder] if folder else []), *sorted(names)]
    if not patterns:
        return []
    args = [a for p in patterns for a in ("-e", p)]
    proc = subprocess.run(["git", "-C", str(repo), "grep", "-nIF", "--untracked", *args, "--", *LINK_FILES],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode > 1:
        raise GateError(f"git grep: {proc.stderr.strip()}")
    own = {*docs, *cards}
    whole_folder = re.compile(rf"{re.escape(folder)}(?![\w-])") if folder else None
    found = []
    for line in proc.stdout.splitlines():
        path, number, text = line.split(":", 2)
        if path in own or ARCHIVED.search(text):
            continue
        if (whole_folder and whole_folder.search(text)) or any(n in text for n in names):
            found.append(f"{path}:{number}: {text.strip()[:120]}")
    return found


def stray_changes(repo: Path, project: str, changes: list[Change], cards: list[str]) -> list[str]:
    globs: list[str] = []
    for card in cards:
        try:
            globs += parse_card((repo / card).read_text(encoding="utf-8-sig", errors="replace"))[0]
        except CardError:
            continue
    paths = [c.path for c in changes if not c.path.startswith("docs/")]
    if globs:
        scope = Scope(globs)
        return [p for p in paths if not scope.allows(p)]
    protected = (f"{project}/ProjectSettings/", f"{project}/Packages/")
    return [p for p in paths if p.endswith(UNITY_CONTENT) or p.startswith(protected)]


def resolve_feature(repo: Path, name: str | None) -> str | None:
    branch = current_branch(repo)
    own = branch.removeprefix("feature/") if branch.startswith("feature/") else None
    if name is None or name == own:
        return own
    folder = f"docs/features/{name}"
    if not (repo / folder).is_dir() and not git(repo, "log", "-1", "--format=%h", "HEAD", "--", folder).strip():
        raise GateError(f"no feature '{name}': {folder} is neither on disk nor in this branch's history")
    return name


def main(argv: list[str] | None = None) -> int:
    p = parser(__doc__.splitlines()[0])
    p.add_argument("--feature", default=None, help="feature name (default: the branch name after feature/)")
    p.add_argument("--list", action="store_true", help="print every candidate and the stray changes; always exits 0")
    p.add_argument("--keep", action="append", default=[], metavar="GLOB", help="path that stays on purpose (repeatable)")
    p.add_argument("--from", dest="from_rev", default=None, help="feature already merged: the merge's first parent")
    p.add_argument("--to", dest="to_rev", default=None, help="feature already merged: the merge commit")
    args = p.parse_args(argv)
    if bool(args.from_rev) != bool(args.to_rev):
        raise GateError("--from and --to go together")
    repo = repo_root(args.repo)
    project = resolve_project(repo, args.project)
    feature = resolve_feature(repo, args.feature)
    base = args.from_rev or merge_base(repo, args.base or DEFAULT_BASE)
    changes = feature_changes(repo, base, args.to_rev)
    assemblies = Assemblies(repo, project, git(repo, "rev-parse", base).strip())

    found: dict[str, list[str]] = {"tests": [], "harness": [], "hooks": [], "docs": [], "links": []}
    for c in changes:
        if is_test_file(repo, assemblies, c.path):
            if c.status == "A":
                found["tests"].append(c.path)
        elif is_harness_file(assemblies.assets, c.path):
            if c.status == "A":
                found["harness"].append(c.path)
            elif read_at(repo, base, c.old_path or c.path) != (repo / c.path).read_text(encoding="utf-8", errors="replace"):
                found["harness"].append(f"{c.path} (was there before, changed by the feature)")
        elif c.path.endswith(".cs"):
            found["hooks"] += new_hooks(repo, base, c)
    branch = current_branch(repo)
    folder = repo / "docs" / "features" / feature if feature else None
    docs = sorted(f.relative_to(repo).as_posix() for f in folder.rglob("*") if f.is_file()) if folder and folder.is_dir() else []
    cards = cards_naming(repo, [f"docs/features/{feature}", f"feature/{feature}"] if feature else [branch])
    found["docs"] = docs + cards
    found["links"] = open_links(repo, feature, docs, cards, f"{base}..{args.to_rev or 'HEAD'}")

    keep = Scope(args.keep)
    left = {k: [i for i in items if not keep.allows(re.split(r":\d+: | \(was ", i)[0])] for k, items in found.items()}
    kept = sum(map(len, found.values())) - sum(map(len, left.values()))
    about = f"feature {feature}" if feature else f"branch {branch}"
    counts = ", ".join(f"{len(v)} {k}" for k, v in left.items() if v) or "nothing left"
    summary = f"{counts} ({about}, {kept} kept)"

    if args.list:
        print(f"LIST {GATE}: {summary}")
        groups = {**left, "stray changes (no card allows them)" if cards else "changed Unity content": stray_changes(
            repo, project, [c for c in changes if c.path not in {*left['tests'], *left['harness']}], cards)}
        for name, items in groups.items():
            print(f"{name}: {len(items)}")
            for item in items:
                print(f"  {item}")
        return 0
    details = [f"{k}: {item}" for k, items in left.items() for item in items]
    return finish(repo, GATE, not details, summary, details)


if __name__ == "__main__":
    exit_with(GATE, main)
