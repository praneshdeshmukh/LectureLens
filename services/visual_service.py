from pathlib import Path

from multimodal.visual_index import load_visual_index


# Map YouTube IDs to existing local visual indexes
VIDEO_FOLDERS = {
    "J7DzL2_Na80": "mit_linear_algebra"
}


def search_visuals(video_id, query, top_k=3):

    query = query.strip()

    if not query:
        raise ValueError("Query cannot be empty.")

    # Resolve storage directory
    folder_id = VIDEO_FOLDERS.get(video_id, video_id)

    folder_path = Path("data") / folder_id

    # Check visual index availability
    if not (folder_path / "visual_index.faiss").is_file():
        raise FileNotFoundError(
            "Visual index is unavailable for this lecture."
        )

    # Load visual index and metadata
    index, frames = load_visual_index(folder_id)

    # Load CLIP only when visual search is requested
    from multimodal.visual_retriever import visual_search

    # Perform visual retrieval
    results = visual_search(
        query,
        index,
        frames,
        k=top_k
    )

    formatted_results = []

    for frame in results:

        timestamp = int(frame["timestamp"])

        frame_id = frame["frame_id"]

        formatted_results.append({
            "frame_id": frame_id,
            "timestamp": frame["timestamp"],
            "visual_score": round(
                frame["visual_score"], 4
            ),
            "image_url": (
                f"/frames/{video_id}/{frame_id}"
            ),
            "youtube_url": (
                "https://www.youtube.com/watch?"
                f"v={video_id}&t={timestamp}s"
            )
        })

    return {
        "video_id": video_id,
        "query": query,
        "results": formatted_results
    }