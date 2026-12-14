import re
from retrieval.hybrid_retriever import hybrid_search
from retrieval.reranker import rerank_chunks

def timestamp_to_seconds(timestamp):

    # Split timestamp using ":"
    minutes, seconds = timestamp.strip().split(":")

    # Validate numeric input
    if not minutes.isdecimal() or not seconds.isdecimal():
        raise ValueError("Invalid timestamp format.")

    # Convert minutes and seconds into integers
    minutes = int(minutes)
    seconds = int(seconds)

    # Validate seconds are between 0 and 59
    if not 0 <= seconds <= 59:
        raise ValueError("Seconds must be between 0 and 59.")

    # Return total seconds
    return minutes * 60 + seconds

def extract_time_range(query):

    # Extract timestamps using regex
    timestamps = re.findall(r"\b\d{1,2}:\d{2}\b", query)

    # Check whether exactly two timestamps exist
    if len(timestamps) != 2:
        raise ValueError("Please provide exactly two timestamps.")

    # Convert both timestamps into seconds
    start_time = timestamp_to_seconds(timestamps[0])
    end_time = timestamp_to_seconds(timestamps[1])

    # Validate that start_time < end_time
    if start_time >= end_time:
        raise ValueError("Start time must be less than end time.")

    # Return start_time and end_time
    return start_time, end_time

def time_range_search(query, formatted_chunks):

    # Extract requested time range
    start_time, end_time = extract_time_range(query)

    results = []

    # Iterate through all chunks
    for chunk in formatted_chunks:

        chunk_start = chunk["start_time"]
        chunk_end = chunk["end_time"]

        # Check whether intervals overlap
        if chunk_start < end_time and chunk_end > start_time:
            results.append(chunk.copy())

    return results

def seconds_to_timestamp(seconds):

    seconds = int(seconds)

    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    remaining_seconds = seconds % 60

    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{remaining_seconds:02d}"

    return f"{minutes:02d}:{remaining_seconds:02d}"

def timestamp_search(query, index, bm25,
                     formatted_chunks, top_k=3):

    # Retrieve candidate chunks
    candidate_chunks = hybrid_search(
        query,
        index,
        bm25,
        formatted_chunks,
        candidate_k=10,
        top_k=10
    )

    # Rerank candidates
    results = rerank_chunks(
        query,
        candidate_chunks,
        top_k=top_k
    )

    timestamp_results = []

    for chunk in results:

        start = seconds_to_timestamp(chunk["start_time"])
        end = seconds_to_timestamp(chunk["end_time"])

        video_id = chunk["video_id"]
        seconds = int(chunk["start_time"])

        url = (
            f"https://www.youtube.com/watch?"
            f"v={video_id}&t={seconds}s"
        )

        timestamp_results.append({
            "chunk_id": chunk["chunk_id"],
            "start": start,
            "end": end,
            "url": url,
            "text": chunk["text"],
            "rerank_score": chunk["rerank_score"]
        })

    return timestamp_results

if __name__ == "__main__":

    from indexing.vector_store import load_index

    video_id = "eMlx5fFNoYc"

    index, formatted_chunks = load_index(video_id)

    query = "Explain from 10:30 to 15:45"

    results = time_range_search(query, formatted_chunks)

    for chunk in results:
        print("Chunk ID:", chunk["chunk_id"])
        print("Start:", chunk["start_time"])
        print("End:", chunk["end_time"])
        print("Text:", chunk["text"][:150])
        print("-" * 50)