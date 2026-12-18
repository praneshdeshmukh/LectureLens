# LectureLens

Search a captioned YouTube video, ask questions and jump to the supporting sections. For visual search, add an authorized MP4 of the same video. The included 30-second demo uses sample answers.

## Windows quick start

Start Docker Desktop with Linux containers. Extract the complete ZIP to a fresh folder. Choose one launcher.

- **Start-Gemini.cmd** uses your existing key at `%USERPROFILE%\.lecturelens\gemini.key`. The app runs locally. Gemini receives questions, relevant transcript text and translation requests. Provider quotas and billing settings apply.
- **Start-Local.cmd** starts Ollama and downloads Qwen 2.5 3B in Docker. No separate Ollama, Python, Node or API key is needed. First launch needs internet and several GB of disk space. CPU inference may be slow.
- **Stop.cmd** stops this copy and preserves its data. Stop it before switching modes.

The launcher opens http://127.0.0.1:7861 after startup. The original project's volumes, working files and port 7860 stay separate. The first launch downloads fresh model files. No Google Cloud project or public deployment is required.

## Try a lecture

1. Paste [MIT's Geometry of Linear Equations](https://www.youtube.com/watch?v=J7DzL2_Na80) and select **Load lecture**.
2. Choose English, हिन्दी or Hinglish. Try “Column picture kya hai?” and click a source timestamp. The selector also controls new summaries.
3. For visual search, select an authorized, uncut matching MP4 and load the same URL again. After upload, you can chat while the status updates. Once ready, search **Visuals** for “intersecting lines on a blackboard”.
4. Reload the same URL without the file to reuse its last successful visual index.

## How it works

LectureLens prefers English captions, then Hindi. It can use translated captions or translate chunks to English for indexing. It recognizes Devanagari and common Roman Hindi words. Select Hinglish for mixed-language questions. Retrieval combines BM25 and FAISS, reranks candidates and checks evidence before generating answers. Timestamped source links let you verify model output. Translation, captions and citations can contain errors.

FFmpeg samples the matching MP4 every five seconds. A change filter keeps representative frames and CLIP ranks them against a text query. Chat can show a related frame inside the cited time range. Answers use transcript evidence. The app does not interpret silent scenes or transcribe standalone uploads.

## Limits

- YouTube must serve accessible English or Hindi captions to the running app. A URL supplies no video frames. The app does not download YouTube video files.
- One background upload job at a time, up to 2 GiB, three hours and 4096 × 2160 pixels. The duration check cannot confirm the content matches. The file must start at the same time as the YouTube video.
- The temporary MP4 is removed after sampling or handled failure. Selected images, index versions, captions and summary caches remain in Docker volumes. Interrupted jobs may leave temporary files. Re-submit after restart.
- Intended for a trusted local user. The API has no login. Keep it bound to localhost. Development logs may include queries.

See [DOCKER.md](DOCKER.md) for terminal commands and testing.
