# retryloop

A small retry helper for Python 3.10 and later.

- One decorator: `@retry(times=5, backoff=2.0, jitter=True)`.
- Exponential backoff with full jitter.
- Synchronous functions only; there is no asyncio support.
- No dependencies.
- Retries on any exception unless you pass `on=(TimeoutError,)`.
- MIT licence. Latest release 1.4.0 (2026-09).

## Example

```python
from retryloop import retry

@retry(times=3, on=(ConnectionError,))
def fetch_config():
    ...
```
