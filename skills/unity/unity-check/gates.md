# unity-check: fixing a file gate

Read the section of the gate that failed. Re-check one gate on its own with its script in `${CLAUDE_PLUGIN_ROOT}/scripts/unity/` (`format_check.py`, `asset_check.py`, `scope_check.py`, `code_rules.py`; same `--project`, optional `--base`), then run `file_gates.py run` again.

## format
Changed `.cs` files under `Assets/`, checked against the project's `.editorconfig`. Fix the file; leave files the task did not touch as they are.

## assets
`.meta` pairs, orphans and GUIDs on disk, and every `.meta` staged or committed together with its asset. Unity writes `.meta` files on refresh: fix a missing or broken one by refreshing in the Editor, or ask the human.

## scope
Changed files against the card's `scope` block. `ProjectSettings/` and `Packages/` need the human's approval, and tests may not be deleted or weakened. The task's own card needs no `allow` line: its status and results may change, its `scope` block may not. When the work needs more scope, ask the human; after a yes, commit the card's new scope and run `file_gates.py begin` again.

## code-rules
New violations only, in changed non-test `.cs` files:
- KIT001: `UnityEditor` in runtime code outside `#if UNITY_EDITOR`.
- KIT002: scene searches or `SendMessage` in `Update`, `LateUpdate`, `FixedUpdate` or `OnGUI`.
- KIT003: LINQ in those methods.
- KIT004: `Debug.Log`.

Fix the code. A justified exception is `// kit-allow KIT00N: <reason>`, on the same line or alone on the line above; the PASS line counts them, so the reviewer sees each one. Every `kit-allow` carries a real reason.
