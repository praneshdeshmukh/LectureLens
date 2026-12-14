import os
import json
import faiss
import numpy as np

from indexing.vector_store import create_index


def build_visual_index(video_id):

    folder_path = os.path.join("data", video_id)

    embeddings_path = os.path.join(
        folder_path,
        "visual_embeddings.npy"
    )

    frames_path = os.path.join(
        folder_path,
        "selected_frames.json"
    )

    # Load visual embeddings
    embeddings = np.load(embeddings_path)

    # Load frame metadata
    with open(frames_path, "r", encoding="utf-8") as file:
        frames = json.load(file)

    # Validate embedding and metadata alignment
    if len(embeddings) != len(frames):
        raise ValueError(
            "Embedding count and frame count mismatch."
        )

    # Create FAISS index
    index = create_index(embeddings)

    # Save visual index
    index_path = os.path.join(
        folder_path,
        "visual_index.faiss"
    )

    faiss.write_index(index, index_path)

    return index

def load_visual_index(video_id):

    folder_path = os.path.join("data", video_id)

    index_path = os.path.join(
        folder_path,
        "visual_index.faiss"
    )

    frames_path = os.path.join(
        folder_path,
        "selected_frames.json"
    )

    # Load FAISS index
    index = faiss.read_index(index_path)

    # Load corresponding frame metadata
    with open(frames_path, "r", encoding="utf-8") as file:
        frames = json.load(file)

    if index.ntotal != len(frames):
        raise ValueError(
            "Visual index and frame metadata mismatch."
        )

    return index, frames

if __name__ == "__main__":

    video_id = "mit_linear_algebra"

    # Build and save index
    build_visual_index(video_id)

    print("Visual index saved successfully.")

    # Reload index
    index, frames = load_visual_index(video_id)

    print("Total vectors:", index.ntotal)
    print("Dimensions:", index.d)
    print("Total frames:", len(frames))

    