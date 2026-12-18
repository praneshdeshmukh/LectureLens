from ingestion.language_processor import english_query, translate
from generation.citations import normalize_citations
from time import perf_counter
from uuid import uuid4

from indexing.vector_store import load_index, index_exists

from retrieval.sparse_retriever import create_bm25_index
from retrieval.hybrid_retriever import hybrid_search
from retrieval.reranker import rerank_chunks

from retrieval.comparison_retriever import (
    comparison_search,
    decompose_comparison_query
)

from retrieval.time_retriever import time_range_search

from routing.query_router import route_query

from corrective.corrective_retriever import corrective_retrieval

from generation.context_builder import build_context

from generation.prompt import (
    build_prompt,
    build_comparison_prompt
)

from generation.generator import (
    generate_answer,
    regenerate_answer
)

from generation.citations import validate_citations

def format_sources(valid_citations, results):

    sources = []

    for number in sorted(set(valid_citations)):

        chunk = results[number - 1]

        video_id = chunk["video_id"]

        timestamp = int(chunk["start_time"])

        sources.append({
            "source_number": number,
            "start_time": chunk["start_time"],
            "end_time": chunk["end_time"],
            "url": (
                "https://www.youtube.com/watch?"
                f"v={video_id}&t={timestamp}s"
            )
        })

    return sources

def ask_question(video_id, query, language="en"):

    started = perf_counter()
    request_id = uuid4().hex[:8]

    def timed(fn, *args, **kwargs):
        before = perf_counter()
        try:
            return fn(*args, **kwargs)
        finally:
            elapsed = perf_counter() - before
            print(f"QA {request_id} {fn.__name__} {elapsed:.3f}s", flush=True)

    try:
        if not index_exists(video_id):
            raise FileNotFoundError("Load this lecture first.")
        english = timed(english_query, query, language)
        result = _ask_question(video_id, english, timed)
        result["question"] = query.strip()
        if language != "en":
            result["answer"] = timed(translate, result["answer"], language)
        if result["sources"]:
            from services.visual_service import attach_frames
            timed(attach_frames, video_id, english, result["sources"])
        return result
    finally:
        print(f"QA {request_id} total {perf_counter() - started:.3f}s", flush=True)


def _ask_question(video_id, query, timed):
    query = query.strip()

    if not query:
        raise ValueError("Question cannot be empty.")

    # Check whether lecture exists
    if not index_exists(video_id):
        raise FileNotFoundError(
            "Lecture not found. Please ingest it first."
        )

    # Load existing index
    index, formatted_chunks = timed(load_index, video_id)

    bm25 = timed(create_bm25_index, formatted_chunks)

    # Identify question category
    category = timed(route_query, query)

    subqueries = None

    fallback = {
        "video_id": video_id,
        "question": query,
        "category": category,
        "answer": (
            "I could not find enough information "
            "in the retrieved lecture content."
        ),
        "sources": []
    }

    # Summary handled by separate endpoint
    if category == "summary":
        raise ValueError(
            "Use the /summary endpoint for lecture summaries."
        )

    # Time-range retrieval
    if category == "time_range":

        results = timed(time_range_search,
            query,
            formatted_chunks
        )

    # Comparison retrieval
    elif category == "comparison":

        subqueries = timed(decompose_comparison_query, query)

        results = timed(comparison_search,
            query,
            index,
            bm25,
            formatted_chunks,
            top_k=2,
            subqueries=subqueries
        )

    # Conceptual and timestamp retrieval
    else:

        candidates = timed(hybrid_search,
            query,
            index,
            bm25,
            formatted_chunks,
            candidate_k=10,
            top_k=10
        )

        results = timed(rerank_chunks,
            query,
            candidates,
            top_k=3
        )

    # Apply corrective retrieval
    if category in ["conceptual", "comparison"]:

        results = timed(corrective_retrieval,
            query,
            results,
            index,
            bm25,
            formatted_chunks,
            subqueries
        )

    if not results:
        return fallback

    # Timestamp questions
    if category == "timestamp":

        return {
            "video_id": video_id,
            "question": query,
            "category": category,
            "answer": "Potentially relevant lecture segments.",
            "sources": format_sources(
                range(1, len(results) + 1),
                results
            )
        }

    # Build context
    context = timed(build_context, results)

    # Select generation prompt
    if category == "comparison":
        prompt = build_comparison_prompt(query, context)
    else:
        prompt = build_prompt(query, context)

    # Generate answer
    answer = normalize_citations(timed(generate_answer, prompt))

    # Validate citations
    valid, invalid = timed(validate_citations, answer, results)

    refused = answer.strip().lower().startswith(
        "i could not find enough information"
    )

    # Retry once
    if refused or not valid or invalid:

        answer = normalize_citations(timed(regenerate_answer, prompt))

        valid, invalid = timed(validate_citations, answer, results)

        refused = answer.strip().lower().startswith(
            "i could not find enough information"
        )

    # Final validation
    if refused or not valid or invalid:
        return fallback

    # Format sources
    sources = format_sources(valid, results)

    return {
        "video_id": video_id,
        "question": query,
        "category": category,
        "answer": answer,
        "sources": sources
    }
