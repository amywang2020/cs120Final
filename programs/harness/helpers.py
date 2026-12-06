import json
import os
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

lock = threading.Lock()


def now():
    return datetime.now(timezone.utc).isoformat()


def read_jsonl(path):
    rows = []
    if os.path.exists(path):
        with open(path) as file:
            for line in file:
                if line.strip():
                    rows.append(json.loads(line))
    return rows


def append_jsonl(path, row):
    with lock:
        with open(path, "a") as file:
            file.write(json.dumps(row) + "\n")


def run_jobs(rows, job, workers, max_failures_in_a_row):
    state = {"finished": 0, "failures_in_a_row": 0, "stop": False}

    def run_one(row):
        if state["stop"]:
            return
        worked, message = job(row)
        with lock:
            state["finished"] = state["finished"] + 1
            print(f"[{state['finished']}/{len(rows)}] {message}")
            if worked:
                state["failures_in_a_row"] = 0
            else:
                state["failures_in_a_row"] = state["failures_in_a_row"] + 1
                if state["failures_in_a_row"] >= max_failures_in_a_row and not state["stop"]:
                    state["stop"] = True
                    print(f"Stopping: {max_failures_in_a_row} failures in a row. Check the errors file.")

    pool = ThreadPoolExecutor(max_workers=workers)
    futures = []
    for row in rows:
        futures.append(pool.submit(run_one, row))
    try:
        for future in futures:
            future.result()
    except KeyboardInterrupt:
        state["stop"] = True
        print("Stopping after the conversations already in progress finish...")
        pool.shutdown(wait=True, cancel_futures=True)
        sys.exit(1)
    pool.shutdown()
