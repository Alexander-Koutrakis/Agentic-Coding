---
name: unity-perf-harness
description: Measure the cost of a Unity rendering feature with a Play Mode sweep (e.g. 1k to 100k instances), get median/p95 in ms for main thread, render thread, GPU and the feature's own marker, and fit the ms cost per 1000 instances. Use when a graphics feature needs a perf harness, a budget check or a regression check.
---

# unity-perf-harness

## When to use
A graphics feature is done only when its harness runs and is within budget. Use this skill to build the harness for a feature, run it, and report the cost. The harness is designed **with the human per feature**: the defaults below are a starting point; the human decides what is swept and what the budget is.

To read one marker's time and GC without a sweep (a quick A/B, a UI or script cost), follow `${CLAUDE_PLUGIN_ROOT}/skills/unity/unity-perf-harness/profiler-frames.md` instead.

## Inputs & access
- Agree with the human first and write it into `Perf/<feature>/feature.json`: the swept parameter and its points, the budget (`per_1000` and/or `total_at` a real in-game count), the reference scene, and `fit_min_n` if light loads are unreliable. Ask; the human sets the budget.
- The library in `Assets/Kit/Perf/` (`Kit.Perf`: `PerfRunner`, `PerfRunWriter`), with a working reference: the toy feature in `Toy/` and its sweep `Tests/PlayMode/ToyInstancesSweepTests.cs`. If the project has no `Assets/Kit/Perf/`, ask the human, then copy `${CLAUDE_PLUGIN_ROOT}/templates/unity-perf/` there (new projects get it from `init_project.py --perf`), refresh so Unity writes the `.meta` files, and commit them with it.
- Skills `unity-wait-ready`, `unity-check`. UnityMCP `run_tests`, `get_test_job`, `read_console`.
- Script `${CLAUDE_PLUGIN_ROOT}/scripts/unity/perf_analyze.py` (Python, reads files only).

## Steps
1. **Instrument the feature.** Wrap its CPU work in a `ProfilerMarker` (category `Scripts`) with a stable name, and pass that name as `PerfRunConfig.FeatureMarker`. (Per-pass GPU time via `ProfilingSampler` is not wired yet.)
2. **Write the sweep test** in a PlayMode test assembly, copying `ToyInstancesSweepTests`: fixed camera, seed and resolution; the swept parameter set per point; a baseline point (N = 0, feature on) first and last; the other points repeated 3 times in shuffled order; label `sweep-n<N>-i<index>`. Defaults: `WarmupFrames = 100`, `MeasuredFrames = 300`. Put at least 4 points in the loaded range (GPU time at light load is unreliable, see below). Mark long tests with `[Timeout]`.
3. **Compile.** Run `unity-wait-ready`; fix console errors (`types=["error"]`).
4. **Run the sweep through `run_tests`** (`mode="PlayMode"`, `assembly_names`, `test_names=[<the sweep test>]`, `init_timeout=120000`), then `get_test_job(wait_timeout=60)` until done. Ask the human to keep the Editor window focused during the run. `manage_editor play` stalls while the Editor is unfocused, so measure only through `run_tests`. Afterwards restore `ProjectSettings/` as in `unity-check` step 7.
5. **Analyze:** `python -I "${CLAUDE_PLUGIN_ROOT}/scripts/unity/perf_analyze.py" Perf/<feature>` (add `--fit-min-n <N>` if the light-load points bend the fit). It analyzes the latest session, writes `Perf/<feature>/report.json`, prints a short summary and exits 0 (ok), 1 (a budget failed) or 2 (bad data).
6. **Read the result critically** (see validate), then report.

## How to validate
- The test passed: every run has `timing_frames == measured_frames` and `recorder_frames == measured_frames`; `gpu_valid` is true. GPU time reads 0 while the Editor is unfocused, so `gpu_valid` false calls for a rerun with the Editor focused.
- `perf_analyze` exit code is 0 and `errors` is empty (it rejects runs that mix commits, machines or settings, and CSV vs `run.json` mismatches).
- Fits: trust a slope only when the verdict is `linear` (R^2 >= 0.98, upper and lower half slopes within 1.5x). If it says `not linear`, report the per-point medians instead of one number, or refit with `--fit-min-n` and say so.
- Check `run_spread_pct` per point and the baseline `drift` warnings: a drift above 10% means the machine state changed; rerun before trusting small differences.
- Known traps:
  - Frame time is capped when vsync is on; `PerfRunner` turns vsync off and restores it.
  - GPU time at light load is inflated and unstable (clock ramp), so low-N points can sit above the line. Judge GPU slope from the loaded range.
  - Main-thread time carries no signal for a GPU-bound feature; the feature's own marker is the primary CPU metric.
  - A `ProfilerRecorder` that reaches its capacity drops its oldest samples and its `Count` goes wrong; `PerfRunner` gives it headroom and fails a wrapped run. Keep that headroom.
  - Whole-frame GC has a ~20 KB Editor floor; it cannot prove "0 alloc".
  - Editor numbers are relative only: compare slopes and ON vs OFF on one machine, never to another machine.
  - Measure over normal frames. A synchronous render loop in one `execute_code` call (about 1,400 `Camera.Render()` at 1080p) crashed the Editor with a D3D12 timeout; keep render work per tool call to a handful of frames.

## What to return
One block, with real numbers:
`<feature>: <n> runs, sweep <points>. feature_ms 0.019 ms/1k (R^2 0.999, linear); gpu_ms 0.032 ms/1k + 0.88 ms fixed (R^2 1.000, fit n >= 10000); render_ms ...; budget gpu per_1000 <= X: PASS/FAIL; warnings: ...`
Plus the path of `report.json`, the session id, and what was not verified (player build, per-pass GPU).

## Approvals
- Ask the human for the sweep points, the budget and the reference scene before building the harness, and before adding `Assets/Kit/Perf/` to a project.
- Ask before changing `ProjectSettings/`.
- Commit `feature.json` and accepted baselines only; leave `Perf/*/runs/`, `index.jsonl` and `report.json` out of commits.
