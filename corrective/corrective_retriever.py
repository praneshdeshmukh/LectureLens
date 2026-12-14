from retrieval.hybrid_retriever import hybrid_search
from retrieval.reranker import rerank_chunks

from corrective.retrieval_evaluator import evaluate_retrieval
from corrective.query_rewriter import rewrite_query

def merge_chunks(original_results, new_results):

    merged_results = []
    seen_ids = set()

    for chunk in original_results + new_results:

        chunk_id = chunk["chunk_id"]

        # Skip duplicate chunks
        if chunk_id in seen_ids:
            continue

        seen_ids.add(chunk_id)

        merged_results.append(chunk)

    return merged_results

def retrieve_missing_information(
    missing_information,
    index,
    bm25,
    formatted_chunks,
    top_k=2
):

    additional_results = []

    for missing_query in missing_information:

        # Rewrite the missing query
        rewritten_query = rewrite_query(missing_query)

        print("\nMissing information:", missing_query)
        print("Rewritten query:", rewritten_query)

        # Perform hybrid retrieval
        candidates = hybrid_search(
            rewritten_query,
            index,
            bm25,
            formatted_chunks,
            candidate_k=10,
            top_k=10
        )

        # Rerank against original information need
        reranked_results = rerank_chunks(
            missing_query,
            candidates,
            top_k=top_k
        )

        # Merge additional evidence
        additional_results = merge_chunks(
            additional_results,
            reranked_results
        )

    return additional_results

def corrective_retrieval(
    query,
    results,
    index,
    bm25,
    formatted_chunks,
    subqueries=None
):

    # Evaluate existing evidence
    evaluation = evaluate_retrieval(
        query,
        results,
        subqueries
    )

    print("\nInitial evaluation:", evaluation["category"])

    # Return immediately if evidence is sufficient
    if evaluation["category"] == "sufficient":
        return results

    print("Performing corrective retrieval...")

    # Identify missing information
    missing_information = evaluation["missing_information"]

    # Retrieve additional evidence
    additional_results = retrieve_missing_information(
        missing_information,
        index,
        bm25,
        formatted_chunks
    )

    # Merge original and corrective results
    merged_results = merge_chunks(
        results,
        additional_results
    )

    print("Original chunks:", len(results))
    print("Merged chunks:", len(merged_results))

    # Avoid repeating evaluation on unchanged evidence
    if len(merged_results) == len(results):
        print("No additional evidence found.")
        return []

    # Re-evaluate using the original question
    final_evaluation = evaluate_retrieval(
        query,
        merged_results,
        subqueries
    )

    print("Final evaluation:", final_evaluation["category"])

    # Return evidence only if sufficient
    if final_evaluation["category"] == "sufficient":
        return merged_results

    # Stop after one corrective attempt
    return []

if __name__ == "__main__":

    from indexing.vector_store import load_index
    from retrieval.sparse_retriever import create_bm25_index

    video_id = "eMlx5fFNoYc"

    index, formatted_chunks = load_index(video_id)

    bm25 = create_bm25_index(formatted_chunks)

    queries = [
        "What is self-attention?",
        "Why do we hide future words during training?",
        "What is binary search?"
    ]

    for query in queries:

        print("\n" + "=" * 60)
        print("Question:", query)

        candidates = hybrid_search(
            query,
            index,
            bm25,
            formatted_chunks,
            candidate_k=10,
            top_k=10
        )

        results = rerank_chunks(
            query,
            candidates,
            top_k=3
        )

        final_results = corrective_retrieval(
            query,
            results,
            index,
            bm25,
            formatted_chunks
        )

        print("Final chunks:", [
            chunk["chunk_id"]
            for chunk in final_results
        ])

        