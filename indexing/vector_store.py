import faiss
import os
import json

def create_index(embeddings):

    # Extract embedding dimension dynamically
    dim = embeddings.shape[1]

    # Initialize FAISS index
    index = faiss.IndexFlatIP(dim)

    # Add embeddings
    index.add(embeddings)

    # Return index
    return index

def save_index(index, formatted_chunks, video_id):

    # Create a folder path using video_id
    folder_path = os.path.join("data", video_id)

    # Create the folder if it does not exist
    os.makedirs(folder_path, exist_ok=True)

    # Save the FAISS index
    index_path = os.path.join(folder_path, "index.faiss")
    faiss.write_index(index, index_path)

    # Save formatted_chunks as JSON
    chunks_path = os.path.join(folder_path, "chunks.json")

    with open(chunks_path, "w", encoding="utf-8") as file:
        json.dump(formatted_chunks, file, indent=4)

def load_index(video_id):

    # Construct folder path
    folder_path = os.path.join("data", video_id)

    # Construct index and chunks file paths
    index_path = os.path.join(folder_path, "index.faiss")
    chunk_path = os.path.join(folder_path, "chunks.json")

    # Load FAISS index
    index = faiss.read_index(index_path)

    # Load JSON metadata
    with open(chunk_path, "r", encoding="utf-8") as file:
        formatted_chunks = json.load(file)

    # Return both index and formatted_chunks
    return index, formatted_chunks

def index_exists(video_id):

    # Construct folder path
    folder_path = os.path.join("data", video_id)

    # Construct index and chunks file paths
    index_path = os.path.join(folder_path, "index.faiss")
    chunk_path = os.path.join(folder_path, "chunks.json")

    # Check whether both files exist
    if os.path.isfile(index_path) and os.path.isfile(chunk_path):
        # Return True or False
        return True
    else:
        return False