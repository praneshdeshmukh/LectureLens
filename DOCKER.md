# LectureLens local Docker setup

Run commands from the project root. Docker Desktop uses Linux containers.
The default local override uses an NVIDIA GPU and checks the existing Qwen model.
On a new machine with GPU support, initially run these commands.

    docker compose up -d ollama
    docker compose exec ollama ollama pull qwen2.5:3b
    docker compose up -d --build

For subsequent sessions run `docker compose up -d`. Stop with `docker compose stop`.
Keep the named volumes for Ollama and Hugging Face. Rebuild after changing the
frontend or files outside the read-only bind mounts. Restart app after changing
mounted Python modules. The override preloads Qwen before API startup.
Use `docker compose logs --tail 60 app ollama pull` for troubleshooting.

Open http://localhost:7860 and check http://localhost:7860/api/health.
Load https://www.youtube.com/watch?v=J7DzL2_Na80 before the first benchmark.
Run `python evaluation/measure_warm.py` for three questions. Startup is excluded.
The benchmark displays recent logs, which may also contain earlier requests.

The one-worker app checkpoints summaries in data/<video_id>/summary_cache_v1.json.
New inputs or changed summarizer code invalidate the cache. Weights alone do not.
Visual search requires precomputed frames and indexes. Keep trusted data locally.
This setup binds to loopback and lacks public authentication and rate limits.

For a CPU-only installation use `docker compose -f compose.yaml up --build`.
This skips the GPU override and preloader and runs the base model pull service.
