---
name: unity-check
description: The Unity verification gate. Run the file gates (format, asset integrity, scope, code rules), then refresh and compile, read console errors, run EditMode (and optionally PlayMode) tests through UnityMCP, and return one PASS/FAIL line with evidence. Use before saying any Unity task is done.
---

# unity-check

## When to use
At the end of every Unity change, before you report done, commit or hand off. A task is not done while this gate fails.

## Inputs & access
- The Unity project path, relative to the repo root.
- The task card, `docs/tasks/<NNN-name>.md`, for the scope gate. Without a card (for example a check on `main`) the scope gate does not run and the result line says `scope: no card`.
- Scripts in `${CLAUDE_PLUGIN_ROOT}/scripts/unity/`, run from the repo root with `uv` (they read files and git only), and the .NET SDK for `dotnet format`.
- Skill `unity-wait-ready`. UnityMCP `read_console`, `run_tests`, `get_test_job`, `execute_code`.
- Test assemblies: the ones the card names. `Tests: none` on the card means `--compile-only` in step 8. If the card names none, run the assemblies you added or touched; if unsure, all of EditMode.
- Batch-mode tests cannot run while the Editor has the project open.

## Steps
0. **File gates.** Run them right after your last edit, before any Unity refresh (about 10 s on an idle machine, up to 2 minutes while the Editor imports). From the repo root:
   ```
   uv run --no-project python "${CLAUDE_PLUGIN_ROOT}/scripts/unity/file_gates.py" begin --project "<project>" --card docs/tasks/<card>.md
   uv run --no-project python "${CLAUDE_PLUGIN_ROOT}/scripts/unity/file_gates.py" run --project "<project>"
   ```
   - `begin` runs once, when the task starts, before your first edit. It records HEAD as the task's base, with the card and the branch, so every gate compares against that base and earlier committed work (brief, plan, other cards) is never flagged. On a feature branch, run it for each card after the previous card's commit. With no record for the current branch the base is `main`. With no card, skip `begin`.
   - `run` runs format, assets, scope and code-rules in that order and stops at the first gate that fails.
   - Exit 0 prints `PASS file-gates: ... base <sha>` and saves it; step 8 builds the final line from it.
   - Exit 1 prints `FAIL <gate>: ...` with up to 10 details (full report in `.agent/logs/<gate>.txt`). That line is the result: paste it, then fix the cause with `${CLAUDE_PLUGIN_ROOT}/skills/unity/unity-check/gates.md`. Refresh and compile only after the file gates pass.
   - Exit 2 (`ERROR ...`: a bad path, a missing tool, an unreadable card): the result is `FAIL <gate>: ERROR ...` with the script's text. Fix the call and run it again.
1. **Compile.** Run `unity-wait-ready`. Not ready is FAIL.
2. **Console errors.** `read_console` with `action="get"`, `types=["error"]`, `count="20"`. Skip only the bridge's own lines: their text starts with `MCP-FOR-UNITY` after rich-text tags. Any other error is FAIL, with its entries (file, line, column, CS or UNT code) as the evidence; stop here, since tests would run against stale assemblies. A `UNT` error comes from the Unity analyzers (severities in `Assets/Default.ruleset`): fix the code and keep the ruleset as it is.
   **Analyzers loaded?** Right after `unity-wait-ready`, before any console clear, read warnings once with `filter_text="CS8032"` and once with `filter_text="analyzer"`. A `CS8032` or "analyzer ... could not be loaded" line is `FAIL analyzers: not loaded` plus that line.
3. **Warnings.** `read_console` with `types=["warning"]`, skipping the bridge's lines. Fix the warnings you introduced and list the others. Count the `UNT` ones as `analyzer warnings: N` (they do not fail the gate); N goes into step 8.
4. **Run tests.** With `Tests: none`, go to step 7 and use `--compile-only` in step 8 (`finish` refuses it when the task changed test code).
   - First check for unsaved scenes: the test runner saves dirty scenes to disk. Through `execute_code`, read `isDirty` of every loaded scene (`EditorSceneManager.sceneCount`, `GetSceneAt`). If one is dirty, stop and ask the human to save or discard it.
   - `run_tests` with `mode="EditMode"`, `assembly_names=[...]`, `include_failed_tests=true`. PlayMode: `mode="PlayMode"`, `init_timeout=120000`. If a run is rejected as already running, call `run_tests` with `clear_stuck=true` once and retry once.
5. **Wait for results.** `get_test_job` with `wait_timeout=30` until `status` is `succeeded` or `failed`. After about 5 minutes, report a timeout as FAIL.
6. **Collect failures.** On `failed`, read `progress.failures_so_far[]`: `full_name`, and `message` with expected vs actual.
7. **Console again.** Read errors once more; errors from the run are FAIL.
   After a PlayMode run, check `git status <project>/ProjectSettings`: the runner can leave `m_EnterPlayModeOptions` changed in `EditorSettings.asset`. When `git diff` on that file shows only that line, set `EditorSettings.enterPlayModeOptions` back to the committed value through `execute_code`, then run `git restore` on that one file; with other changes in the diff, ask the human. Restore through git because `SaveAssetIfDirty` does nothing for `ProjectSettings/` files, and `SaveAssets` writes every unsaved asset in the Editor.
8. **Compose the PASS line** with the script; never type it yourself:
   ```
   uv run --no-project python "${CLAUDE_PLUGIN_ROOT}/scripts/unity/file_gates.py" finish --project "<project>" --editor "3/3 EditMode (Kit.Canary.Tests.EditMode)" --errors 0 --warnings 0 --analyzer-warnings 0
   ```
   `--editor` takes the real `passed/total`, mode and assemblies from the test job; `Tests: none` uses `--compile-only` in its place (the line then says `compile-only (no tests run)`). `finish` prints PASS only when the file gates ran on exactly the files now in the tree (otherwise `FAIL stale`: an edit came after `run`, so run it again), passed equals total, total is above 0, and errors are 0.

## How to validate
- `file_gates.py finish` printed a `PASS` line.
- A total of 0 is FAIL: a wrong assembly name, tests that did not compile, or no test assembly in the project (`git ls-files` shows no `.asmdef` under a `Tests` folder). For the last, install the canary with the kit's `init_project.py` (3 EditMode tests in `Assets/Kit/Canary/`) or add real tests.
- Known-good reference: `Kit.Canary.Tests.EditMode`, 3 tests, all pass.
- The scripts' own tests: `uv run --no-project --with pytest pytest "${CLAUDE_PLUGIN_ROOT}/scripts/unity/tests" -q`.

## What to return
The line `finish` printed, or the FAIL line, then the evidence: script output, console lines or the job's failure messages, pasted as they are. For example:
- `PASS 3/3 EditMode (Kit.Canary.Tests.EditMode), format ok (2 files), assets ok (55 assets, 55 .meta, 0 changed in git), scope ok (4 changed files in scope, tests may-not-change), code-rules ok (2 files, 0 new violations, 0 suppressed), analyzer warnings 0, 0 errors, 0 warnings`
- `FAIL compile: CanaryMath.cs(9,35): error CS1002: ; expected`

## Approvals
- A dirty scene before tests: the human saves or discards it.
- Change tests only when the task is to change them; report a failing test as it is.
