"""Run from the LectureLens root on Windows using Python's standard library."""
import json
import re
import subprocess
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

BASE = "http://127.0.0.1:7860/api"
QUESTIONS = [
    "What is the column picture of a matrix?",
    "What is the row picture of linear equations?",
    "What is a linear combination of vectors?",
]


def logs():
    output = subprocess.check_output(
        ["docker", "compose", "logs", "--no-color", "--tail", "200", "app"],
        encoding="utf-8", errors="replace")
    for line in output.splitlines():
        if "Warm-up" in line or re.search(r"QA [a-f0-9]{8} ", line):
            print(line)


def benchmark():
    print("Waiting for API startup (up to four minutes)...", flush=True)
    deadline = time.monotonic() + 240
    while True:
        try:
            with urlopen(BASE + "/health", timeout=3) as response:
                if response.status == 200:
                    break
        except OSError:
            pass
        if time.monotonic() >= deadline:
            raise SystemExit("API unavailable. Check docker compose logs --tail 30 app")
        time.sleep(2)

    times = []
    for question in QUESTIONS:
        print(question, flush=True)
        body = {"video_id": "J7DzL2_Na80", "question": question}
        request = Request(BASE + "/ask", data=json.dumps(body).encode(),
                          headers={"Content-Type": "application/json"})
        start = time.perf_counter()
        with urlopen(request, timeout=240) as response:
            result = json.load(response)
        elapsed = time.perf_counter() - start
        times.append(elapsed)
        print(f"{elapsed:.2f}s | {result['category']} | {len(result['sources'])} sources")
        print(result["answer"], flush=True)
    print(f"Mean API time (startup excluded) {sum(times)/len(times):.2f}s")


if __name__ == "__main__":
    try:
        benchmark()
    except HTTPError as exc:
        raise SystemExit(f"HTTP {exc.code} {exc.read().decode(errors='replace')[:400]}")
    except OSError as exc:
        raise SystemExit(f"Benchmark stopped ({exc})")
    finally:
        logs()
