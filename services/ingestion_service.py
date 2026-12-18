from threading import Lock
from ingestion.language_processor import translate, HINDI

import re

from utils.url_parser import extract_video_id
from ingestion.transcript_loader import load_transcript
from ingestion.chunker import create_chunks, format_chunks
from indexing.embeddings import generate_embeddings

from indexing.vector_store import (
    create_index,
    save_index,
    load_index,
    index_exists
)


_ingest_lock = Lock()

def ingest_video(url):
    with _ingest_lock:
        return _ingest(url)

def _ingest(url):

    # Extract video ID
    video_id = extract_video_id(url)

    if not video_id or not re.fullmatch(
        r"[A-Za-z0-9_-]{11}", video_id
    ):
        raise ValueError("Invalid YouTube video URL.")

    # Check whether lecture is already indexed
    if index_exists(video_id):

        index, formatted_chunks = load_index(video_id)

        return {
            "video_id": video_id,
            "total_chunks": len(formatted_chunks),
            "cached": True,
            "message": "Existing lecture loaded successfully."
        }

    # Fetch transcript
    snippets = load_transcript(video_id)

    if not snippets:
        raise ValueError("No transcript content available.")

    # Create chunks
    chunks = create_chunks(
        snippets,
        max_size=1000,
        overlap_size=200
    )

    # Format chunks
    formatted_chunks = format_chunks(chunks)

    for chunk in formatted_chunks:
        chunk["source_language"] = snippets[0].get("source_language", "en")
        if snippets[0].get("language") == "hi" or HINDI.search(chunk["text"]):
            chunk["original_text"] = chunk["text"]
            chunk["text"] = translate(chunk["text"], "en")

    # Generate embeddings
    embeddings = generate_embeddings(formatted_chunks)

    # Create FAISS index
    index = create_index(embeddings)

    # Save FAISS index and metadata
    save_index(index, formatted_chunks, video_id)

    return {
        "video_id": video_id,
        "total_chunks": len(formatted_chunks),
        "cached": False,
        "message": "Lecture indexed successfully."
    }