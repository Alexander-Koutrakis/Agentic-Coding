# unity-wait-ready: fallback without a resource reader

`execute_code` runs read-only C# in the Editor. This probe reports the compile state and whether a domain reload has happened since the previous probe (`AppDomain` data is lost on reload):
```csharp
var d = System.AppDomain.CurrentDomain;
bool fresh = d.GetData("kit.probe") == null;
d.SetData("kit.probe", "1");
return new { compiling = UnityEditor.EditorApplication.isCompiling, updating = UnityEditor.EditorApplication.isUpdating, fresh };
```
1. Run the probe once (`action="execute"`). It marks the domain; ignore its result.
2. `refresh_unity` with `compile="request"`, `scope="all"`. Note `compile_started`.
3. Run the probe again every 2-3 s. A call that errors or times out means a reload is under way: wait and retry.
4. Ready when `compiling` and `updating` are false **and** (`fresh` is true, or `compile_started` was false). `fresh` true means a reload happened after step 1, so the new code is loaded.
5. A compile **error** causes no reload, so `fresh` stays false. If `compiling` has been false for 10 s with `compile_started` true and no `fresh`, read errors with `read_console` (`types=["error"]`): errors mean the compile failed (report them as the evidence); none means keep polling until the 120 s limit.
6. Give up after about 120 s, as in the skill. Return the same line, ending `(fallback)`.
