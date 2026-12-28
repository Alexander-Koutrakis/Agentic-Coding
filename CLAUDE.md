# Agentic Coding Kit — agent rules

Start every session: if no skill named `agentic-kit:*` is listed, the kit plugin is not loaded: stop and tell the human to set the user environment variable `CLAUDE_CODE_PLUGIN_DIRS` to this repo's path and restart (or start with `claude --plugin-dir .`). Skills hold `${CLAUDE_PLUGIN_ROOT}` paths that only resolve when invoked by name, so never read a `SKILL.md` by path to follow it. Then read `docs/HANDOFF.md`.
End every session: add an entry to the HANDOFF session log, update "Current state" and "Next step", commit.

## Layout
- Kit docs: `docs/` (plan, handoff) · `README.md` for users · plugin `agentic-kit` (D31): skills `skills/<track>/<name>/SKILL.md`, scripts `scripts/`, templates `templates/` (project files for `init_project.py` in `templates/project/`)
- `docs/IMPLEMENTATION_PLAN.md` holds the goals, principles and the decisions log (D-numbers, cited across the kit). Read a decision before you change what it decided, and log new human decisions there.
- Rules for agents working in a Unity project live in `templates/project/CLAUDE.md`, which `init_project.py` installs. Change them there.
- No Unity project lives in this repo (D32). The old test project (Unity 6000.3.10f1, URP 17.3, with the `Kit.Spike` and `Kit.Perf` canaries) is in git history, last present at commit `1deeaff`; to use it, clone this repo into a separate folder and check that commit out there (`git clone . ../unity-test-snapshot`, then `git -C ../unity-test-snapshot checkout 1deeaff`).

## Feature pipeline (plan §4.6)
- Roles are skills: `agentic-kit:architect`, `director`, `plan-reviewer`, `csharp-coder`, `shader-coder`, `code-reviewer`, `closeout`. When you act as a role, invoke its skill first and follow it.
- Agents: `agents/scout.md` answers broad lookup questions on a cheaper model (D38).
- Style guides: `skills/style/` (`csharp-architecture`, `csharp-performance`, `shader`, `minimal-code`). Load only the ones your role skill names. A project may keep its own version of a guide in its `skills/style/`; the role skills read that one first.
- Formats: `templates/` (`feature.md`, `implementation-plan.md`, `task-card.md`). Briefs live in `docs/features/<name>/`, cards in `docs/tasks/`.
- Repeated mistakes go to `logs/friction-log.md`.

## Checks
- `just check` runs the Python script tests (about 90 s). The Unity side is checked with `agentic-kit:unity-check` inside a real Unity project; report which of the two you ran.
- A command that may exceed 60 s runs with `run_in_background` and a `timeout` from the start.

## Git
- Branching (D30): one branch per **feature** (`feature/<name>`) with **one commit per task card**; a standalone task (a gate fix, a spike) gets its own `task/<NNN>-<name>`. Run `file_gates.py begin` at the start of every card, after the previous card's commit. Commit with clear messages. Never push; merge into `main` only after the human's yes for that branch (D36). Branches live in this one checkout; start agent sessions without a worktree (D33).
- Once per clone: `python scripts/core/setup_git.py` (Git LFS hooks and the UnityYAMLMerge driver named in `.gitattributes`).

## Reporting
Show evidence, not claims: the console output, the test result, the numbers.
