from ingestion.language_processor import translate_notes
from utils import llm_provider
"""Checkpoint sections under data/ for the single-worker LectureLens app."""
import hashlib
import json
from pathlib import Path
from threading import Lock
from time import monotonic

from generation.summarizer import group_chunks, summarize_group
from indexing.vector_store import index_exists

# Serialize summaries on this small machine. A second request reads the first's work.
_summary_lock = Lock()


def generate_lecture_summary(video_id, language="en"):
    if not index_exists(video_id):
        raise FileNotFoundError("Lecture not found. Please ingest it first.")
    directory = Path("data") / video_id
    with _summary_lock:
        raw = (directory / "chunks.json").read_bytes()
        chunks = json.loads(raw)
        if not chunks:
            raise ValueError("No lecture content available.")
        groups = group_chunks(chunks)
        digest = hashlib.sha256(raw)
        for name in ("generation/summarizer.py", "generation/generator.py", __file__):
            digest.update((Path(__file__).resolve().parents[1]/name).read_bytes())
        signature = digest.hexdigest()
        signature += llm_provider.MODEL
        path = directory / f"summary_cache_v2_{llm_provider.PROVIDER}_{language}.json"
        state = {}
        if path.exists():
            try:
                state = json.loads(path.read_text(encoding="utf-8"))
            except (ValueError, OSError):
                print("Ignoring unreadable summary cache.", flush=True)
        if not isinstance(state, dict) or state.get("signature") != signature:
            state = {}
        sections = state.get("sections", [])
        previous = set(state.get("previous", []))
        print(f"{video_id}: {len(sections)}/{len(groups)} sections cached", flush=True)
        for number, group in enumerate(groups, 1):
            if number <= len(sections):
                continue
            start = monotonic()
            print(f"{video_id}: summarizing {number}/{len(groups)}", flush=True)
            result = summarize_group(group, previous)
            seconds = int(result["start_time"])
            sections.append({
                "section_number": number,
                "start_time": result["start_time"],
                "end_time": result["end_time"],
                "summary": translate_notes(result["summary"], language),
                "url": f"https://www.youtube.com/watch?v={video_id}&t={seconds}s",
            })
            temp = path.with_suffix(".tmp")
            temp.write_text(json.dumps({"signature": signature, "sections": sections,
                                        "previous": sorted(previous)}), encoding="utf-8")
            temp.replace(path)
            print(f"{video_id}: saved {number}/{len(groups)} in {monotonic()-start:.1f}s", flush=True)
        return {"video_id": video_id, "total_sections": len(sections), "sections": sections}
