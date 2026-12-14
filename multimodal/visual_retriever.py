from multimodal.visual_embeddings import generate_visual_query_embedding
from multimodal.visual_index import load_visual_index


def visual_search(query, index, frames, k=3):

    # Generate CLIP query embedding
    query_embedding = generate_visual_query_embedding(query)

    # Search visual FAISS index
    scores, indices = index.search(query_embedding, k)

    results = []

    # Retrieve corresponding frames
    for i, idx in enumerate(indices[0]):

        if idx == -1:
            continue

        frame = frames[idx].copy()

        # Add similarity score
        frame["visual_score"] = float(scores[0][i])

        results.append(frame)

    return results

if __name__ == "__main__":

    video_id = "mit_linear_algebra"

    index, frames = load_visual_index(video_id)

    while True:

        query = input("\nEnter visual query: ").strip()

        if query.lower() in ["exit", "quit"]:
            break

        if not query:
            continue

        results = visual_search(
            query,
            index,
            frames,
            k=3
        )

        print("\nRetrieved Frames")

        for result in results:

            timestamp = int(result["timestamp"])

            minutes = timestamp // 60
            seconds = timestamp % 60

            print("Frame ID:", result["frame_id"])

            print(
                "Similarity:",
                round(result["visual_score"], 4)
            )

            print("Timestamp:", f"{minutes:02d}:{seconds:02d}")

            print("Image:", result["frame_path"])

            print("-" * 60)