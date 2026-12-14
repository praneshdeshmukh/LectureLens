from indexing.vector_store import load_index
from retrieval.sparse_retriever import create_bm25_index

from corrective.corrective_retriever import corrective_retrieval


def test_recovery():

    video_id = "eMlx5fFNoYc"

    # Load existing index
    index, formatted_chunks = load_index(video_id)

    # Create BM25 index
    bm25 = create_bm25_index(formatted_chunks)

    # Question about masking
    query = "Why do we hide future words during training?"

    # Simulate poor initial retrieval
    initial_results = [formatted_chunks[0].copy()]

    # Known relevant chunk IDs
    relevant_ids = {15, 16, 17}

    print("Question:", query)

    print("\nInitial chunks:")

    for chunk in initial_results:
        print("Chunk ID:", chunk["chunk_id"])
        print("Text:", chunk["text"][:200])

    print("-" * 60)

    # Perform corrective retrieval
    final_results = corrective_retrieval(
        query,
        initial_results,
        index,
        bm25,
        formatted_chunks
    )

    print("\nFinal chunks:")

    for chunk in final_results:
        print("Chunk ID:", chunk["chunk_id"])
        print("Text:", chunk["text"][:200])
        print("-" * 60)

    # Extract final chunk IDs
    final_ids = {
        chunk["chunk_id"] for chunk in final_results
    }

    # Check whether relevant chunks were recovered
    recovered = final_ids.intersection(relevant_ids)

    print("Recovered relevant chunks:", recovered)

    if recovered:
        print("Recovery test: PASSED")
    else:
        print("Recovery test: FAILED")


if __name__ == "__main__":
    test_recovery()