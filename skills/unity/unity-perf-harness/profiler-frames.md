# unity-perf-harness: one marker from profiler frames

A quick measurement without a sweep: the time and GC of one marker, read from the same frames. Run each step in Play Mode through `execute_code`.

1. Start: `ProfilerDriver.ClearAllFrames(); ProfilerDriver.profileEditor = false; ProfilerDriver.enabled = true;`
2. Let frames run. With the Editor unfocused, Play Mode frames advance mostly while tool calls come in: poll `ProfilerDriver.lastFrameIndex` with cheap `execute_code` calls until enough frames are captured.
3. Stop: `ProfilerDriver.enabled = false;`
4. For each of the last N frames: `ProfilerDriver.GetHierarchyFrameDataView(frame, 0, HierarchyFrameDataView.ViewModes.MergeSamplesWithTheSameName, HierarchyFrameDataView.columnDontSort, false)`. Walk the items from `GetRootItemID()` with `GetItemChildren`, match `GetItemMarkerID(item)` against `view.GetMarkerId("<marker>")`, and read that item's `columnTotalTime` and `columnGcMemory`. Dispose each view.
5. Report median and p95 over the frames, never a single frame.

1000 frames take about 0.6 s in one `execute_code` call. Read samples this way rather than from a `ProfilerRecorder`'s `Count`, which goes wrong once the recorder wraps.
