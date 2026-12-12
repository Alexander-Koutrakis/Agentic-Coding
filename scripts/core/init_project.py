"""Write the project-owned kit files into a target Unity repo (a plugin cannot ship them).

    python init_project.py --target PATH [--name NAME] [--unity-project REL] [--no-canary] [--perf]

Writes CLAUDE.md, .gitattributes, docs/HANDOFF.md, logs/friction-log.md from the kit's templates/project/, and
the canary (templates/unity-canary/ -> <unity project>/Assets/Kit/Canary/: a tiny assembly with 3 EditMode tests, so
the first `unity-check` has tests to run and a known-good PASS). --no-canary skips it. --perf also writes the perf
harness library (templates/unity-perf/ -> <unity project>/Assets/Kit/Perf/: Kit.Perf, a toy feature and its PlayMode
sweep test), which `unity-perf-harness` builds on. Unity creates the .meta files when the Editor refreshes; commit
them with the files.
Never overwrites: a file that already exists is reported as SKIPPED and left alone.
--unity-project defaults to the one folder under the target that holds Assets/ and ProjectSettings/.
Exit 0 ok, 2 bad input. Next step it prints: run setup_git.py once in the target.
"""
from __future__ import annotations

import argparse
import datetime
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[2]


def find_unity_project(target: Path) -> str | None:
    found = [p.parent for p in target.glob("**/ProjectSettings/ProjectVersion.txt") if (p.parent.parent / "Assets").is_dir()]
    found = [p for p in found if "Library" not in p.parts]
    if len(found) != 1:
        return None
    return found[0].parent.relative_to(target).as_posix() or "."


def fill(text: str, values: dict[str, str]) -> str:
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", value)
    return text


def attributes_text(kit: Path = KIT) -> str:
    return (kit / ".gitattributes").read_text(encoding="utf-8")


def copy_tree(src: Path, root: str) -> list[tuple[str, str]]:
    return [(f"{root}/{p.relative_to(src).as_posix()}", p.read_text(encoding="utf-8")) for p in sorted(src.rglob("*")) if p.is_file()]


def plan(kit: Path, values: dict[str, str], canary: bool = False, perf: bool = False) -> list[tuple[str, str]]:
    tpl = kit / "templates" / "project"
    read = lambda name: fill((tpl / name).read_text(encoding="utf-8"), values)  # noqa: E731
    files = [
        ("CLAUDE.md", read("CLAUDE.md")),
        (".gitattributes", attributes_text(kit)),
        ("docs/HANDOFF.md", read("HANDOFF.md")),
        ("logs/friction-log.md", read("friction-log.md")),
    ]
    kit_assets = f"{values['unity_project']}/Assets/Kit".removeprefix("./")
    if canary:
        files += copy_tree(kit / "templates" / "unity-canary", f"{kit_assets}/Canary")
    if perf:
        files += copy_tree(kit / "templates" / "unity-perf", f"{kit_assets}/Perf")
    return files


def main(argv: list[str] | None = None, kit: Path = KIT) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--target", required=True)
    parser.add_argument("--name")
    parser.add_argument("--unity-project")
    parser.add_argument("--no-canary", action="store_true", help="do not install the canary test assembly")
    parser.add_argument("--perf", action="store_true", help="also install the perf harness library (Assets/Kit/Perf)")
    args = parser.parse_args(argv)

    target = Path(args.target).resolve()
    if not (target / ".git").exists():
        print(f"FAIL init: not a git repo root: {target}")
        return 2
    unity = args.unity_project or find_unity_project(target)
    if unity is None or not (target / unity / "Assets").is_dir():
        print("FAIL init: could not find exactly one Unity project; pass --unity-project <folder relative to the repo root>")
        return 2
    values = {"name": args.name or target.name, "unity_project": unity, "date": datetime.date.today().isoformat()}

    written, skipped = [], []
    for rel, text in plan(kit, values, canary=not args.no_canary, perf=args.perf):
        path = target / rel
        if path.exists():
            skipped.append(rel)
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        written.append(rel)
    print(f"PASS init: wrote {len(written)} ({', '.join(written) or '-'}); SKIPPED existing {len(skipped)} ({', '.join(skipped) or '-'}); unity project '{unity}'")
    if any("Kit/Canary/" in rel or "Kit/Perf/" in rel for rel in written):
        print("Kit assets written without .meta files: open the project in Unity (it creates them), then commit them with their .meta files.")
    print(f"Next, in the target: python \"{(kit / 'scripts/core/setup_git.py').as_posix()}\" --repo .")
    return 0


if __name__ == "__main__":
    sys.exit(main())
