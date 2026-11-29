# light-dashboard proofs

**HEAD**: 785c495
**Tree**: clean
**Shell**: C:/Program Files/Git\bin\bash.exe
**Result**: 5 pass, 0 fail

| Check | Proof | Result |
| --- | --- | --- |
| C1 | `run home / test_shell ok` | pass |
| C2 | `run home / test_prices ok` | pass |
| C3 | `run home / test_filters ok` | pass |
| C4 | `run home / test_snapshot ok` | pass |
| C5 | `run home / test_reflow ok` | pass |

## Output

`Run home` - exit 0

```
2026-11-29 21:23:20.186 WARNING streamlit.runtime.caching.cache_data_api: No runtime found, using MemoryCacheStorageManager
2026-11-29 21:23:20.187 WARNING streamlit.runtime.caching.cache_data_api: No runtime found, using MemoryCacheStorageManager
2026-11-29 21:23:20.191 WARNING streamlit.runtime.caching.cache_data_api: No runtime found, using MemoryCacheStorageManager
2026-11-29 21:23:20.194 WARNING streamlit.runtime.caching.cache_data_api: No runtime found, using MemoryCacheStorageManager
2026-11-29 21:23:20.195 WARNING streamlit.runtime.caching.cache_data_api: No runtime found, using MemoryCacheStorageManager
test_filters (test_light_dashboard.DashboardTests.test_filters) ... ok
test_prices (test_light_dashboard.DashboardTests.test_prices) ... ok
test_reflow (test_light_dashboard.DashboardTests.test_reflow) ... ok
test_shell (test_light_dashboard.DashboardTests.test_shell) ... ok
test_snapshot (test_light_dashboard.DashboardTests.test_snapshot) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.401s

OK
```
