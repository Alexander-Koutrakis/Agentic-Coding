# HANDOFF

Read this first; read `docs/IMPLEMENTATION_PLAN.md` when a change touches a decision it records. Update it at the end of every session
(newest entry on top, keep "Current state" and "Next step" current).

## Current state
- Phase: **1 — Verification (Unity)**. The repo is the kit only: no Unity project inside (D32). It is a Claude Code plugin (`agentic-kit`, D31) plus `scripts/core/init_project.py` for target projects; `README.md` has the install steps.
- Built and exercised on the old test project (git history, last at commit `1deeaff`): the loop edit → refresh → wait → console → tests through UnityMCP (`unity-wait-ready`, `unity-check`), the file gates (`scripts/unity/file_gates.py`: format, assets, scope, code rules; one recorded base per card, D28), the perf harness (`unity-perf-harness`, `perf_analyze.py`), and the feature pipeline (role skills, style guides, templates, `docs_check.py`; run end to end once, D25).
- Git: `.gitattributes` (LF, UnityYAMLMerge, LFS for new binaries) with `setup_git.py` + `unity_merge.py` (D29); one branch per feature, one commit per task card (D30).
- Script tests: `pytest scripts` (262 passed). Unity-side behaviour is checked only inside a real Unity project.
- Not pushed: the human pushes (`main`).

## Next step
1. **Prove the kit on a real Unity project** (the human's): `init_project.py`, `setup_git.py`, then `agentic-kit:unity-check` on the clean tree. Expect rough edges: the gates assume a branch named `main`; `csharp-coder` loads but is missing from the model's skill listing; nothing was run with the plugin loaded against a live Editor yet. Fix what breaks, log repeats in `logs/friction-log.md`.
2. Open friction items: T1-1 to T1-7 and T1-13 to T1-18 in `logs/friction-log.md` (rows about grass or paths in the old test project are history).
3. Gate follow-ups: KIT005 (max 3 parameters); fail on `UNT` performance warnings in changed files only; new-violations check counts per file and rule; `unity-check` does not verify the analyzer DLL's `RoslynAnalyzer` label.
4. Perf harness follow-ups: `perf_check.py` as a gate over `report.json`; loaded reference point for the drift check; per-pass GPU time; baselines (`Perf/<feature>/baseline.json`).
5. Perf harness: `Kit.Perf` with its toy feature and sweep test ships again (`templates/unity-perf/`, `init_project.py --perf`, D35); not yet compiled or run in a real project.
6. Open questions: reference machine for perf budgets; Ponytail ladder worth measured; kit for C++/Vulkan later (D8). See plan §6.
7. Later: player-build numbers, visual gate (screenshot diff).

## Session log

### 2026-12-28 (data layout, scout) — task 023
- Plans with C# hot-path tasks list their hot loops and data layout, and their cards carry `Layout:` (D37); `docs_check.py` requires both, so an older hot-path plan or card fails until it is filled in.
- New agent `agents/scout.md` for broad lookups on Haiku (D38); the director and architect send questions to it.
- Model choice, two real questions in Sacrifice checked against the code: Haiku and Sonnet both found every reader of the difficulty value (71k and 100k tokens, about 22 s each); Haiku left look-alikes open until the scout's instructions asked for them (86k tokens). It also got the ways a soul enters and leaves the game right (90k, 61 s). Reports ran past the 400 words asked for.
- Script tests: 309 passed (11 new). Not yet used in a real plan.

### 2026-12-28 (closeout) — task 022
- New role skill `closeout` (D36), script `closeout_check.py`, and `file_gates.py begin --closeout` (no card, whole branch against `main`).
- Tried read-only in the Sacrifice repo on `creature-tactics`, already on `main` (`--from ac023119^1 --to ac023119 --list`): it found the test assembly and one test, a recorder, a perf scene, 23 docs, a stale README link and 5 asset files no card allowed. The skill itself has not closed out a feature yet.
- Script tests: 298 passed (28 new).

### 2026-12-28 (settings restore, card in scope) — task 021
- `unity-check` step 7 no longer calls `AssetDatabase.SaveAssets()`: after a PlayMode run it resets `enterPlayModeOptions` in the Editor and restores `EditorSettings.asset` with git. Checked in the Sacrifice Editor (6000.3.10f1): `SaveAssetIfDirty` leaves a `ProjectSettings/` file unwritten and dirty; the new steps leave no git change and save no other asset. Rehearsed on a simulated leftover, not after a real PlayMode run.
- `scope_check` accepts changes to the task's own card without an `allow` line, unless its scope block changed (DC-7, IS-2). A card that lists itself under `allow` is treated as before.
- Script tests: 270 passed (8 new).

### 2026-12-28 (rules trim landed, from a Sacrifice session)
- Merged `chore/branches-not-worktrees` (D33-D35) into `main`. Until now sessions loaded the installed copy `C:\tools\agentic-kit` at `96f6047`, so the role skills did not point to a project's own style guide.
- Added 12 friction entries (TF-1 to IS-2) that existed only as uncommitted edits in that copy.
- Later the same day the human dropped the installed copy: `CLAUDE_CODE_PLUGIN_DIRS` now points at this working copy (`D:\Agentic Coding\Agentic Coding`), so the checked-out branch is what sessions load. Go back to `main` after work on a task branch. The path has spaces: quote `${CLAUDE_PLUGIN_ROOT}` in every command.
- Script tests: 262 passed. The trimmed Unity skills are still not exercised in Unity.

### 2026-12-12 (rules trim, from a Sacrifice session) — branch `chore/branches-not-worktrees`
- Branches, not worktrees (D33): kit rules, project template. Role skills read a project's own `skills/style/` guide first (D34). `Kit.Perf` restored from `1deeaff` into `templates/unity-perf/`, installed with `init_project.py --perf` (D35).
- Trimmed: this file's rules (Unity, gate and profiler sections live only in `templates/project/CLAUDE.md`; the plan is read on demand); `unity-check` (gate fix notes in `gates.md`), `unity-wait-ready` (fallback in `fallback.md`), `unity-perf-harness` (one-marker recipe in `profiler-frames.md`); source tags removed. Lessons from Sacrifice moved in: dirty scenes before tests, Play Mode settings restore, `SaveAssetIfDirty`, render-loop crash, unfocused GPU time.
- Script tests: `pytest scripts` 262 passed (2 new `init_project --perf` tests). Not exercised in Unity yet: the edited skills and the restored `Kit.Perf` (not compiled in a project since `1deeaff`).

### 2026-10-13 (tag dropped) — task 020
- Deleted the local tag `test-project-snapshot` (human decision: history is enough). References now name commit `1deeaff`, the last commit that holds the test project. Docs only; tests not rerun.

### 2026-10-13 (first install by another agent) — task 019
- A fresh clone and install worked: file gates PASS (696 assets), compile ok, analyzers loaded, console clean; the gate FAILed with `0/0 tests` because the Unity project had no test assemblies. Intended behaviour, but it left no way to a first PASS. Fix: `templates/unity-canary/` (`Kit.Canary` + 3 EditMode tests, from the old Spike fixture) written by `init_project.py` into `Assets/Kit/Canary/` (`--no-canary` skips it); README step 5, the project HANDOFF template and `unity-check` text updated. Not verified in Unity: the canary compiling and running as `PASS 3/3` (needs a project with the Test Framework package).

### 2026-10-13 (LFS/merge, branching, plugin, cleanup) — tasks 015-018
- 015 (D29, D30): `.gitattributes`, `setup_git.py`, `unity_merge.py` (git hands merge drivers extension-less temp files, which UnityYAMLMerge rejects; the wrapper restores the extension), feature-branch rule. Scratch-repo proof: two branches editing neighbouring lines of one scene object conflict in plain git and merge cleanly with the driver.
- 016 (D31): kit as a Claude Code plugin; every kit path in skills, roles and templates is `${CLAUDE_PLUGIN_ROOT}/...`; `init_project.py` + `templates/project/`. A marketplace install copies the whole repo into the plugin cache, so it is not used; load with the env var `CLAUDE_CODE_PLUGIN_DIRS` (a `settings.json` `env` entry is read too late) or `claude --plugin-dir`.
- 017 (D32): Unity test project removed from the repo; last present at commit `1deeaff`.
- 018: cleanup for public use. Removed spike and trial write-ups, old task cards, grass feature docs, research note, the archived log, and the unrelated Grok document; added `README.md`; rewrote this file. One test that copied an old card now builds it inline. Not done: a LICENSE (the human chooses one).
