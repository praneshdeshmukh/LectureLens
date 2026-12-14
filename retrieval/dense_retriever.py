from indexing.embeddings import generate_query_embedding

def dense_search(query, index, formatted_chunks, k=3):

    # Generate query embedding
    query_embedding = generate_query_embedding(query)
    
    # Search FAISS index
    scores, indices =  index.search(query_embedding, k)

    results = []

    # Iterate through retrieved indices
    for i, idx in enumerate(indices[0]):
        # Fetch corresponding chunk and similarity score
        if(idx == -1): 
            continue
        chunk = formatted_chunks[idx].copy()
        chunk["score"] = float(scores[0][i])

        # Append them to results
        results.append(chunk)

    return results