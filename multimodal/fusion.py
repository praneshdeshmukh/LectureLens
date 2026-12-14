from multimodal.visual_index import load_visual_index
from multimodal.visual_retriever import visual_search

from indexing.vector_store import load_index

from retrieval.sparse_retriever import create_bm25_index
from retrieval.hybrid_retriever import hybrid_search
from retrieval.reranker import rerank_chunks


def fuse_results(text_results, visual_results):

    fused_results = []

    for chunk in text_results:

        start_time = chunk["start_time"]
        end_time = chunk["end_time"]

        best_frame = None

        # Frames are already ranked by CLIP similarity
        for frame in visual_results:

            timestamp = frame["timestamp"]

            # Check temporal alignment
            if start_time <= timestamp <= end_time:

                best_frame = frame.copy()
                break

        # Preserve original chunk metadata
        fused_chunk = chunk.copy()

        # Attach corresponding visual evidence
        fused_chunk["visual_frame"] = best_frame

        fused_results.append(fused_chunk)

    return fused_results

def multimodal_search(
    query,
    text_index,
    bm25,
    formatted_chunks,
    visual_index,
    frames,
    top_k=3
):

    # Hybrid text retrieval
    candidates = hybrid_search(
        query,
        text_index,
        bm25,
        formatted_chunks,
        candidate_k=10,
        top_k=10
    )

    # Cross-encoder reranking
    text_results = rerank_chunks(
        query,
        candidates,
        top_k=top_k
    )

    # Visual semantic retrieval
    visual_results = visual_search(
        query,
        visual_index,
        frames,
        k=visual_index.ntotal
    )

    # Combine text and visual evidence
    fused_results = fuse_results(
        text_results,
        visual_results
    )

    return fused_results



if __name__ == "__main__":

    video_id = "mit_linear_algebra"

    # Load text index
    text_index, formatted_chunks = load_index(video_id)

    # Create BM25 index
    bm25 = create_bm25_index(formatted_chunks)

    # Load visual index
    visual_index, frames = load_visual_index(video_id)

    while True:

        query = input("\nEnter question: ").strip()

        if query.lower() in ["exit", "quit"]:
            break

        if not query:
            continue

        results = multimodal_search(
            query,
            text_index,
            bm25,
            formatted_chunks,
            visual_index,
            frames
        )

        for result in results:

            print("\nChunk ID:", result["chunk_id"])

            print(
                "Time range:",
                round(result["start_time"], 2),
                "-",
                round(result["end_time"], 2)
            )

            print("Text:", result["text"][:300])

            frame = result["visual_frame"]

            if frame:

                print("Frame ID:", frame["frame_id"])

                print(
                    "Visual similarity:",
                    round(frame["visual_score"], 4)
                )

                print("Image:", frame["frame_path"])

                timestamp = int(frame["timestamp"])

                url = (
                    "https://www.youtube.com/watch?"
                    f"v={result['video_id']}&t={timestamp}s"
                )

                print("Watch:", url)

            else:
                print("No matching frame available.")

            print("-" * 60)

            