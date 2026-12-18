"""Preload the local Qwen model before starting LectureLens."""
import json
import os
import sys
from time import perf_counter
from urllib.request import Request, urlopen


def preload():
    host = os.environ.get("OLLAMA_HOST", "http://ollama:11434").rstrip("/")
    payload = {"model": "qwen2.5:3b", "stream": False, "keep_alive": "15m",
               "options": {"num_ctx": 4096}}
    request = Request(host + "/api/generate", data=json.dumps(payload).encode(),
                      headers={"Content-Type": "application/json"})
    start = perf_counter()
    print("Warm-up started for qwen2.5:3b", flush=True)
    with urlopen(request, timeout=180) as response:
        data = json.load(response)
    if not isinstance(data, dict) or data.get("done") is not True or data.get("error"):
        raise ValueError("Ollama did not confirm model loading")
    print(f"Warm-up complete in {perf_counter()-start:.2f}s", flush=True)


if __name__ == "__main__":
    try:
        preload()
    except (OSError, ValueError) as exc:
        print(f"Warm-up failed ({exc}). Starting API anyway.", flush=True)
    os.execl(sys.executable, sys.executable, "-m", "uvicorn", "deploy.server:app",
             "--host", "0.0.0.0", "--port", "7860", "--workers", "1")
