# Draft upstream issue (not filed)

Status: draft. Filing it is a public post and waits for Hotragn's approval.

## Title

relate-db 1.6.0: PanicException at interpreter exit when a connection opened on a worker thread is not closed

## Environment

- relate-db 1.6.0 (pip), Python 3.13.5, Linux x86_64.
- The panic comes from pyo3 0.30.1, `src/interpreter_lifecycle.rs:138`.

## Steps to reproduce

```python
import concurrent.futures

import relate

worker = concurrent.futures.ThreadPoolExecutor(max_workers=1)
conn = worker.submit(relate.connect, ":memory:").result()
print(worker.submit(lambda: conn.execute("RETURN 1 AS one").fetchall()).result())
# No conn.close(): the connection is collected during interpreter teardown.
```

The same script is in this repo as `docs/upstream/relate_db_teardown_panic.py`.

## What happens

The script prints `[{'one': 1}]` and exits 0, but stderr shows a Rust panic and an ignored exception:

```text
thread '<unnamed>' (...) panicked at .../pyo3-0.30.1/src/interpreter_lifecycle.rs:138:13:
assertion `left != right` failed: The Python interpreter is not initialized and the `auto-initialize` feature is not enabled.
...
Exception ignored in: <function Connection.__del__ at 0x...>
  File ".../relate/connection.py", line 419, in __del__
  File ".../relate/connection.py", line 396, in close
  File ".../relate/connection.py", line 384, in _rollback_open_transaction
  File ".../relate/connection.py", line 374, in _transaction_open
pyo3_runtime.PanicException: assertion `left != right` failed: The Python interpreter is not initialized ...
```

## What I expected

No panic. `Connection.__del__` runs during teardown, after the interpreter state the native call needs is gone. Either `__del__` should skip the native call when the interpreter is finalizing (`sys.is_finalizing()`), or the native side should not touch Python APIs there.

## What does not trigger it

- The same script with the connection opened and used on the main thread exits without a panic.
- Closing the connection on its owner thread before exit (`worker.submit(conn.close).result()`) exits without a panic.

## Why it matters

The Python guide's threaded-server pattern opens the connection on one worker thread. A server that forgets an explicit close prints a panic on every shutdown. In RxTwin we close on the owner thread in a `finally` and an `atexit` hook (`rxtwin/mcp_server.py`), and `tests/test_tools_mcp.py::test_server_exits_cleanly_when_stdin_closes` checks stderr has no "panicked".
