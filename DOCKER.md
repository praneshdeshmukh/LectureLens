# Docker and verification

Use Docker Compose v2 or newer with Linux containers. Run commands from the extracted project root. Choose a single mode. These terminal commands default to http://127.0.0.1:7860 and use the folder's Compose project name. On Windows, use the launchers instead for the separate port 7861 instance.

| Mode | Command |
|---|---|
| Local CPU | `docker compose -f compose.yaml up --build -d` |
| Local Ollama with NVIDIA support | `docker compose -f compose.yaml -f compose.gpu.yaml up --build -d` |
| Gemini | `docker compose -f compose.cloud.yaml up --build -d` |

Gemini reads a plain text key from ~/.lecturelens/gemini.key outside the repository. Local mode checks the persistent Ollama volume before pulling Qwen. The app uses one Uvicorn worker for in-process job tracking. Use the same Compose flags with `logs --tail 50 app` or `stop` in place of `up --build -d`. For Windows launcher logs use `docker compose -p lecturelens-ready -f compose.yaml logs --tail 50 app`.

## Verification

- The app serves the UI at / and API documentation at /api/docs. GET /api/health checks HTTP readiness only.
- Try the README flow with a previously unseen captioned URL. Check an answer against playback. Verify language selection, timestamp jumps, a repeated summary and an out-of-scope refusal.
- Upload a matching video. Verify a visual result, then try a corrupt MP4 and confirm previous frames remain usable. Restart and reload the same URL to check persistence.
- From a Python 3.12 environment with FastAPI, httpx, NumPy, Pillow and FFmpeg with ffprobe on PATH, run `python -m unittest discover -s tests`. These offline workflow tests substitute deterministic captions, model responses, embeddings, BM25 and vector search. They exercise the API and real video decoding. They do not measure model accuracy.
- The Docker image uses deploy/requirements.txt plus CPU Torch. The root requirements file records the earlier development environment. Evaluation scripts may require extra local dependencies or a running Ollama server.
