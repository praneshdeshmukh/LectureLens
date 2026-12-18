# LectureLens

Ask questions about a captioned YouTube video in English, Hindi or Hinglish. Jump from an answer to the moment the speaker explains it, or search for a diagram by describing what it looks like.

For example, ask **“How do we solve linear equations geometrically?”** In a run on [MIT’s Geometry of Linear Equations](https://www.youtube.com/watch?v=J7DzL2_Na80), LectureLens linked the explanation of intersecting lines to [05:18](https://www.youtube.com/watch?v=J7DzL2_Na80&t=318s). With the matching video indexed, it also surfaced a blackboard frame at [06:25](https://www.youtube.com/watch?v=J7DzL2_Na80&t=385s). The citation starts at the transcript passage. The thumbnail points to a frame inside that passage.

## What you can do

| Input | Available features |
|---|---|
| YouTube URL with accessible English or Hindi captions | Ask questions, compare concepts, search a time range and generate timestamped section summaries |
| Same URL plus an authorized, matching MP4 | All of the above, plus visual search and related frames alongside chat citations |

The app uses captions for answers and CLIP for frame retrieval. It cannot answer questions based solely on a silent scene. Standalone MP4 transcription is unsupported.

## Quick start

Install Git and Docker Desktop with Linux containers, or Docker Engine with Compose v2. Start Docker, then run the following commands in a terminal.

```sh
git clone https://github.com/praneshdeshmukh/LectureLens.git
cd LectureLens
```

Choose one mode. Both serve the React interface and FastAPI backend on your computer. Neither requires a separate Python or Node installation.

### Gemini

Save your own Gemini API key as a single line in `~/.lecturelens/gemini.key` outside the repository. On Windows, use PowerShell to open the file, paste the key in Notepad and save it as plain text.

```powershell
New-Item -ItemType Directory -Force "$HOME\.lecturelens" | Out-Null
notepad "$HOME\.lecturelens\gemini.key"
```

Start the app from the repository root.

```sh
docker compose -f compose.cloud.yaml up -d --build
docker compose -f compose.cloud.yaml logs -f app
```

Gemini receives prompts, questions and relevant transcript text, including text sent for translation. Your provider’s quotas and charges may apply. Video frame processing runs locally.

### Local inference with Ollama

```sh
docker compose up -d --build
docker compose logs -f app
```

Compose starts Ollama and downloads Qwen 2.5 3B if absent. No API key or separate Ollama installation is required. CPU inference can be slow. See [Docker instructions](DOCKER.md) for NVIDIA acceleration.

### Open the app

Once the logs show **Application startup complete**, press Ctrl+C to leave the log viewer. Open [LectureLens](http://127.0.0.1:7860) or the [API docs](http://127.0.0.1:7860/api/docs).

**Windows shortcut** — Instead of the Compose commands, run `Start-Gemini.cmd` or `Start-Local.cmd` after cloning. The launchers open [port 7861](http://127.0.0.1:7861) and use a separate Compose project named `lecturelens-ready`. Use `Stop.cmd` to stop that project. For terminal launches, use `docker compose -f compose.cloud.yaml stop` for Gemini or `docker compose stop` for Ollama.

The first build and model downloads can take several minutes and several GB of disk space. Docker volumes cache models and indexes across restarts of the same Compose project. Visual processing downloads CLIP on first use, about 605 MB.

## Try it

1. Paste `https://www.youtube.com/watch?v=J7DzL2_Na80` and select **Load lecture**.
2. Choose **Hinglish** and ask “Matrix ka row picture aur column picture kaise alag hain?” Select a citation to check the answer against playback.
3. Open **Summary** to generate timestamped notes in the selected language.
4. For visual search, select an authorized, uncut MP4 of the same lecture and load the URL again. You can use chat while frames are indexed.
5. When **Visual search ready** appears, open **Visuals** and search for “a blackboard with intersecting straight lines”. Select a frame to jump to that moment.

The bundled 30-second sample uses scripted answers. Load a YouTube URL to exercise the retrieval pipeline.

## How it works

```mermaid
flowchart TD
    A[YouTube captions] --> B[Timestamped chunks]
    B --> C[FAISS and BM25]
    Q[Question] --> R[Query routing]
    R --> D[Retrieve and rerank]
    C --> D
    D --> E[Evidence check]
    E -->|Supported| F[Generate cited answer]
    E -->|Insufficient| G[Rewrite and retry or abstain]
    G -->|Recovered evidence| F
    M[Matching MP4] --> N[FFmpeg and frame filtering]
    N --> V[CLIP and visual FAISS index]
    V --> S[Visual search]
    V --> H[Match frames to cited intervals]
    F --> H
```

- **Language handling** — English captions are preferred, followed by Hindi. Translation keeps the retrieval index in English. Hindi and Romanized Hindi detection is heuristic. Selecting the intended response language helps with mixed-language questions.
- **Retrieval** — The conceptual question path combines MiniLM semantic search and BM25 keyword search through reciprocal rank fusion. A cross-encoder reranks the candidates. Comparison and time-range questions have dedicated retrieval paths.
- **Grounding** — The corrective step checks evidence and can retry with a rewritten query. Citation validation checks that source numbers exist. A valid number alone cannot guarantee the claim is correct.
- **Visual alignment** — FFmpeg samples every five seconds. Filtering removes similar frames while limiting gaps. CLIP ranks the retained frames by query similarity. Chat selects a matching frame within each cited interval when available.

## Evaluation

An earlier [retrieval benchmark](evaluation/BENCHMARK.md) used 20 questions from one lecture and evaluated the top three results.

| Retrieval method | Recall@3 | Hit rate@3 | MRR@3 |
|---|---:|---:|---:|
| Dense | 0.8000 | 0.85 | 0.7167 |
| BM25 | 0.9000 | 0.95 | 0.8500 |
| Hybrid | 0.9125 | 0.95 | 0.7917 |
| Hybrid with reranking | 0.9375 | 1.00 | 0.9667 |

Reranking placed at least one relevant passage in the top three for all 20 questions. These results describe retrieval on a small sample. They do not measure answer accuracy, multilingual quality or visual relevance. In a separate 12-question answer-or-abstain test, both the baseline and corrective pipeline made 12 correct decisions, so that test showed no improvement from correction.

The [offline tests](tests/test_workflow.py) exercise FastAPI handlers, actual MP4 decoding, language-specific summary caching and recovery from failed uploads. Captions, models and search are simulated. See [verification instructions](DOCKER.md) for dependencies.

```sh
python -m unittest discover -s tests
```

## Operating limits

- YouTube must serve captions to the app. Some videos restrict caption access or embedded playback. A URL alone supplies no video frames.
- Upload one MP4 at a time, up to 2 GiB, three hours and 4096 × 2160 pixels. The file must share the YouTube timeline. A duration check cannot verify the content.
- The app removes the temporary MP4 after sampling or a handled failure. Selected frames, transcripts, indexes and summaries persist in Docker volumes. Interrupted jobs may leave temporary files.
- This is a single-worker application for trusted local use. Keep it on localhost. The API has no login and logs may include questions.
