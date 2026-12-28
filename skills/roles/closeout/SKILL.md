---
name: closeout
description: Close out a finished feature. Move the lasting facts to the READMEs, remove its tests, performance code, docs and task cards, check it again, and merge the clean branch into main after the human's yes. Use when the human asks to close out, clean up or merge a finished feature.
---

# closeout

## When to use
The human asks to close out or merge a feature. `main` gets the feature and nothing that only helped to build it. The merge keeps the branch's commits, so everything removed stays in git history.

## Inputs & access
- The feature's brief, plan and cards, and its diff (`git diff main...HEAD`).
- Scripts in `${CLAUDE_PLUGIN_ROOT}/scripts/unity/`, run from the repo root with `uv run --no-project python "<script>"`: `closeout_check.py` finds leftovers, `file_gates.py` runs the gate, `find_refs.py` finds users of a member.
- Skills `unity-wait-ready`, `unity-check`.
- What to keep: only the tests or performance code the human named, now or in a README's `Kept tests:` line. Everything else the feature added for testing goes.

## Steps
1. **Is it ready?** Be on the feature's branch. Every card is done with a PASS line, and the review its tier asks for ended in `APPROVE`; if not, stop and say what is missing. Collect the acceptance lines nobody checked. Uncommitted files that are not the feature's belong to the human: leave them unstaged.
2. **Test the combination that will ship.** Merge `main` into the branch. Run `file_gates.py begin --project "<project>" --closeout` (the gates now compare the whole branch with `main`), then `unity-check` with the feature's test assemblies. A FAIL ends the closeout. Note `HEAD` as `<last-tested>`: the last commit that holds the tests.
3. **List.** `closeout_check.py --project "<project>" --list`. Show the human the stray changes, each with your reading of it (part of the feature, or an accident of the Editor), and let them decide; restore a rejected one from `main`.
4. **Save what lasts**, before anything is deleted. Into the README next to the code: setup steps, reasons, gotchas, measured results against the budget, how to measure again, and what was never checked. Name `commit <last-tested>` as the place of the tests, harness and full numbers. Check each statement against the code. Kept tests get a line `Kept tests: <path>: <reason>`.
5. **Remove.**
   - Tests and harness with `git rm`, each with its `.meta`, and the `.meta` of folders left empty. An assembly, `InternalsVisibleTo` or scene that a remaining test or tool uses stays.
   - A shared tool the feature changed goes back to its `main` version.
   - Members that existed for them: take every `internal` or `public` member the branch added or widened and run `find_refs.py` on it (`--assets` for serialized ones). No caller left: remove it. Callers only in its own type: make it `private`.
   - Profiler markers, unless the README's measuring steps use them.
   - `docs/features/<name>/`, the feature's cards, links to them, and their lines in the assembly map.

   The game behaves the same afterwards: values, serialized fields and assets stay as they are.
6. **Check the clean version.** Stage the closeout's files. Run `closeout_check.py --project "<project>"` until it prints PASS, with `--keep "<glob>"` for what stays on purpose. Then `unity-check`, with `--compile-only` or the kept tests. When step 5 changed runtime code, also run a scene that uses the feature in Play Mode for a few seconds and read the console: 0 errors.
7. **Commit** the closeout's files as `<name>: closeout`; the body says what was removed and names `<last-tested>`.
8. **Ask.** Show what ships, what was removed, what was never checked, the decisions on stray changes, and both result lines. Then ask to merge `<branch>` into `main`, and wait for the yes.
9. **Merge.**
   ```
   git switch main
   git merge --no-ff <branch> -m "Merge branch '<branch>'" -m "<what ships>. Tests and harness: commit <last-tested>."
   ```
   `git rev-parse main^{tree} <branch>^{tree}` prints the same hash twice: the PASS from step 6 holds for `main`. Two hashes mean `main` moved: run `unity-check` on it. Then delete the branch with `git branch -d`. The human pushes.

## A feature that is already on main
Work on a new branch `chore/closeout-<name>` from `main`, and skip the merge in step 2. Give `closeout_check.py` the feature and its merge in every call: `--feature <name> --from <merge>^1 --to <merge>`. Later features may use what this one added, so check each file's users before removing it.

## How to validate
- `closeout_check.py` printed `PASS closeout`, and `unity-check` printed its PASS line after the last change.
- Every lasting fact from the brief, plan and cards is in a README, or you said why it was dropped.
- `git status` shows only the human's own files.

## What to return
The merge commit, the two PASS lines, what was removed with `<last-tested>`, what was kept and why, what was never checked, and "not pushed".

## Approvals
- The merge into `main`: a yes for this branch, given after step 8.
- Each stray change, and any removal that would change how the game behaves.
