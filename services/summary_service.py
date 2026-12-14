from indexing.vector_store import (
    load_index,
    index_exists
)

from generation.summarizer import summarize_lecture


def generate_lecture_summary(video_id):

    # Check whether lecture exists
    if not index_exists(video_id):
        raise FileNotFoundError(
            "Lecture not found. Please ingest it first."
        )

    # Load formatted chunks
    _, formatted_chunks = load_index(video_id)

    if not formatted_chunks:
        raise ValueError("No lecture content available.")

    # Generate section-wise summaries
    summaries = summarize_lecture(formatted_chunks)

    sections = []

    # Format API response
    for i, section in enumerate(summaries, start=1):

        sections.append({
            "section_number": i,
            "start_time": section["start_time"],
            "end_time": section["end_time"],
            "summary": section["summary"],
            "url": section["url"]
        })

    return {
        "video_id": video_id,
        "total_sections": len(sections),
        "sections": sections
    }