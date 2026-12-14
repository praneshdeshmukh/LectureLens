def precision_at_k(retrieved, relevant, k):
    
    if k <= 0:
        raise ValueError("k must be greater than zero.")

    # Select the first k retrieved chunks
    top_k = retrieved[:k]
    # Count how many are relevant
    relevant_cnt = sum(1 for chunk in top_k if chunk in relevant)
    # Divide by k
    res = relevant_cnt / k
    # Return precision
    return res

def recall_at_k(retrieved, relevant, k):
    if not relevant:
        return None

    # Select the first k retrieved chunks
    top_k = retrieved[:k]
    # Count how many are relevant
    relevant_cnt = sum(1 for chunk in top_k if chunk in relevant)
    # Divide by total number of relevant chunks
    res = relevant_cnt / len(relevant)
    # Return recall
    return res

def hit_at_k(retrieved, relevant, k):
    
    # Iterate through the first k retrieved chunks
    top_k = retrieved[:k]
    
    # Convert relevant items to a set for faster O(1) lookup
    relevant_set = set(relevant)
    
    # If any chunk is relevant, return 1
    for chunk in top_k:
        if chunk in relevant_set:
            return 1
            
    # Otherwise, return 0
    return 0

def reciprocal_rank_at_k(retrieved, relevant, k):

    # Convert relevant chunks to a set
    relevant_set = set(relevant)

    # Iterate through the first k retrieved chunks
    top_k = retrieved[:k]

    # while tracking their rank
    for rank, chunk in enumerate(top_k, start=1):
        # Return reciprocal of the first relevant rank
        if chunk in relevant_set:
            return 1 / rank

    # Return 0 if no relevant chunk is found
    return 0