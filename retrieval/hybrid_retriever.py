from retrieval.dense_retriever import dense_search
from retrieval.sparse_retriever import sparse_search

def reciprocal_rank_fusion(dense_results, sparse_results, K=60):

    rrf_scores = {}

    # Process dense results
    for rank, result in enumerate(dense_results, start=1):
        chunk_id = result["chunk_id"]
        score = 1 / (K + rank)

        rrf_scores[chunk_id] = score

    # Process sparse results
    for rank, result in enumerate(sparse_results, start=1):
        chunk_id = result["chunk_id"]
        score = 1 / (K + rank)

        if chunk_id in rrf_scores:
            rrf_scores[chunk_id] += score
        else:
            rrf_scores[chunk_id] = score

    # Sort chunks by accumulated RRF scores
    ranked_results = sorted(
        rrf_scores.items(),
        key=lambda item: item[1],
        reverse=True
    )

    # Return ranked results
    return ranked_results

def hybrid_search(query, index, bm25, formatted_chunks,
                  candidate_k=10, top_k=3):

    # Perform dense retrieval
    dense_results = dense_search(query, index, formatted_chunks, candidate_k)
    # Perform sparse retrieval
    sparse_results =  sparse_search(query, bm25, formatted_chunks, candidate_k)
    # Apply reciprocal rank fusion
    ranked_results = reciprocal_rank_fusion(dense_results, sparse_results)
    
    results = []

    # Select top_k fused results
    for chunk_id, score in ranked_results[:top_k]:
        # Retrieve corresponding chunk dictionaries
        chunk = formatted_chunks[chunk_id].copy()
        
        # Add RRF score to each dictionary
        chunk["score"] = float(score)

        results.append(chunk)

    return results