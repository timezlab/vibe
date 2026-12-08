# steadyhand

Retry policies for synchronous and asynchronous Python.

- Policies are objects: `Policy(max_attempts=5, wait=Exponential(base=0.5, cap=30))`.
- Works with `async def` functions as well as plain ones.
- Per-exception rules: retry on `ConnectionError`, give up at once on `ValueError`.
- Stops by attempt count or by total elapsed time.
- Depends on `attrs`.
- Apache-2.0 licence. Latest release 0.9.2 (2025-11); the API may change before 1.0.

## Example

```python
from steadyhand import Policy, Exponential

policy = Policy(max_attempts=3, wait=Exponential(base=0.5, cap=10))
config = policy.call(fetch_config)
```
