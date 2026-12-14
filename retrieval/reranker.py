from sentence_transformers import CrossEncoder
import numpy as np
reranker = CrossEncoder(
    "cross-encoder/ms-marco-MiniLM-L-6-v2"
)

def rerank_chunks(query, candidate_chunks, top_k=3):
    
    if not candidate_chunks:
        return []
    
    pairs = []

    # Create query-chunk pairs
    for chunk in candidate_chunks:
        pairs.append([query, chunk["text"]])
    
    # Predict relevance scores
    scores = reranker.predict(pairs)
    
    # Sort indices by relevance scores
    top_indices = np.argsort(scores)[::-1][:top_k]

    results = []    

    # Iterate through top_indices
    for idx in top_indices:
        # Copy the corresponding candidate chunk
        chunk = candidate_chunks[idx].copy()
        # Add a new key called "rerank_score"
        chunk["rerank_score"] = float(scores[idx])
        # Append chunk to results
        results.append(chunk)
    # Return results
    return results