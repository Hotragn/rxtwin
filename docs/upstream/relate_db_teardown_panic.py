"""Minimal repro: relate-db 1.6.0 panics at interpreter exit when a connection opened on a worker thread
is never closed. Run: python docs/upstream/relate_db_teardown_panic.py
"""
import concurrent.futures

import relate

worker = concurrent.futures.ThreadPoolExecutor(max_workers=1)
conn = worker.submit(relate.connect, ":memory:").result()
print(worker.submit(lambda: conn.execute("RETURN 1 AS one").fetchall()).result())
# No conn.close(): the connection is collected during interpreter teardown.
