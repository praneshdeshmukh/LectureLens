import json
import os
import numpy as np
from PIL import Image
from sentence_transformers import SentenceTransformer


# Load CLIP model
model = SentenceTransformer(
    "sentence-transformers/clip-ViT-B-32",
    device="cpu"
)


def generate_visual_embeddings(frames, batch_size=8):

    embeddings = []

    for i in range(0, len(frames), batch_size):

        batch = frames[i:i + batch_size]

        images = []

        # Load images
        for frame in batch:

            with Image.open(frame["frame_path"]) as image:
                images.append(image.convert("RGB"))

        # Generate normalized embeddings
        batch_embeddings = model.encode(
            images,
            normalize_embeddings=True,
            convert_to_numpy=True
        )

        embeddings.append(batch_embeddings)

        print(
            f"Processed {i + len(batch)}/{len(frames)} frames"
        )

    return np.vstack(embeddings).astype("float32")

def generate_visual_query_embedding(query):

    return model.encode(
        [query],
        normalize_embeddings=True,
        convert_to_numpy=True
    ).astype("float32")

if __name__ == "__main__":

    video_id = "mit_linear_algebra"

    folder_path = os.path.join("data", video_id)

    frames_path = os.path.join(
        folder_path,
        "selected_frames.json"
    )

    with open(frames_path, "r", encoding="utf-8") as file:
        frames = json.load(file)

    embeddings = generate_visual_embeddings(frames)

    print("\nEmbedding shape:", embeddings.shape)
    print("Data type:", embeddings.dtype)
    print("Magnitude:", np.linalg.norm(embeddings[0]))

    # Save embeddings
    output_path = os.path.join(
        folder_path,
        "visual_embeddings.npy"
    )

    np.save(output_path, embeddings)

    print("Visual embeddings saved successfully.")