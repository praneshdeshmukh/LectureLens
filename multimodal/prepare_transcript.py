from ingestion.transcript_loader import load_transcript
from ingestion.chunker import create_chunks, format_chunks
from indexing.embeddings import generate_embeddings
from indexing.vector_store import (
    create_index,
    save_index,
    index_exists
)


def prepare_transcript():

    youtube_id = "J7DzL2_Na80"

    folder_id = "mit_linear_algebra"

    # Avoid rebuilding an existing index
    if index_exists(folder_id):
        print("Text index already exists.")
        return

    # Fetch transcript
    snippets = load_transcript(youtube_id)

    print("Total snippets:", len(snippets))

    # Create overlapping chunks
    chunks = create_chunks(
        snippets,
        max_size=1000,
        overlap_size=200
    )

    # Format chunks
    formatted_chunks = format_chunks(chunks)

    print("Total chunks:", len(formatted_chunks))

    # Generate text embeddings
    embeddings = generate_embeddings(formatted_chunks)

    print("Embedding shape:", embeddings.shape)

    # Create text FAISS index
    index = create_index(embeddings)

    # Save alongside the visual index
    save_index(
        index,
        formatted_chunks,
        folder_id
    )

    print("Text index saved successfully.")

    print(
        "Transcript duration:",
        round(snippets[-1]["end_time"], 2)
    )


if __name__ == "__main__":
    prepare_transcript()