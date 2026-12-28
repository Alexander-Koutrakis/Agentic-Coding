---
name: unity-wait-ready
description: After changing Unity scripts or assets, refresh and compile through UnityMCP and wait until the Editor has really finished compiling. Use before reading the console or running tests.
---

# unity-wait-ready

## When to use
After any change to `.cs`, `.asmdef`, `.shader`, `.hlsl` or any asset, and before you read the console or run tests. Also after a domain reload you caused (entering or leaving Play Mode).

`refresh_unity` returns at once with `resulting_state: "compiling"`, even with `wait_for_ready=true`, so its return value is no proof that compiling finished.

## Inputs & access
- UnityMCP tools `refresh_unity`, `read_console`; the resource `mcpforunity://editor/state`, read with the resource tool.
- **No resource reader?** Subagents often cannot load `ReadMcpResourceTool`. Then follow `${CLAUDE_PLUGIN_ROOT}/skills/unity/unity-wait-ready/fallback.md` in place of the steps below; it needs only `refresh_unity`, `execute_code` and `read_console`. A fixed delay is no substitute.
- Do **not** connect to port 6400 yourself: a second connection closes the MCP link.

## Steps
1. Read `mcpforunity://editor/state`. Remember `data.compilation.last_compile_finished_unix_ms` as `B`. If `data.advice.ready_for_tools` is false, wait and read it again.
2. Call `refresh_unity` with `compile="request"`, `scope="all"` (`mode="force"` only when a file changed outside the Editor and nothing picks it up). Note `data.compile_started` in the reply.
3. Poll the resource until **all** of these hold:
   - `data.compilation.is_compiling` is false
   - `data.compilation.is_domain_reload_pending` is false
   - `data.assets.is_updating` is false
   - `data.advice.ready_for_tools` is true
   - `data.compilation.last_compile_finished_unix_ms` is greater than `B`, **or** step 2 reported `compile_started: false`

   If `blocking_reasons` is `["stale_status"]` and `observed_at_unix_ms` has not moved since your last read, reading again does not help: make one cheap tool call (`read_console` with `count="1"`), then read the resource again.
   If the resource comes back mostly `null` (`compilation: null`, `unity_version: null`) or a tool says `Unity instance '...' not found`, the active instance is stale (its `Name@hash` changes when the project folder is renamed or moved). Read `mcpforunity://instances`, call `set_active_instance` with the new `Name@hash`, and start again at step 1.
4. Give up after about 120 s of polling: report "still compiling after 120 s" with the last state, and stop there.

## How to validate
- A compile **error** causes no domain reload (`last_domain_reload_after_unix_ms` stays the same). Judge "finished" by `is_compiling` and `last_compile_finished_unix_ms`, never by the reload timestamp.
- Typical timings: compile 0.1-6 s, domain reload 3-6 s more.

## What to return
One line: `ready: compile 5.6s, reload 5.7s` (from the timestamps) or `NOT READY: <reason>`. With the fallback, `ready: reload seen after 8s (fallback)`.

## Approvals
None. Read-only plus a refresh.
