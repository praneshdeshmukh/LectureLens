import re
from rank_bm25 import BM25Okapi
import numpy as np

def tokenize(text):
    # Convert text to lowercase
    lowercase_text = text.lower()

    # Extract individual words without punctuation
    words = re.findall(r'\b\w+\b', lowercase_text)

    # Return list of tokens
    return words

def create_bm25_index(formatted_chunks):

    tokenized_chunks = []

    # Iterate through formatted_chunks
    for chunk in formatted_chunks:

        # Extract and tokenize each chunk's text
        chunk_text = chunk["text"]
        tokens = tokenize(chunk_text)
    
        # Append tokens to tokenized_chunks
        tokenized_chunks.append(tokens)
        
    # Initialize BM25Okapi
    bm25 = BM25Okapi(tokenized_chunks)
    
    # Return BM25 index
    return bm25

def sparse_search(query, bm25, formatted_chunks, k=3):

    # Tokenize the query
    tokenized_query = tokenize(query)
    
    # Calculate BM25 scores
    scores = bm25.get_scores(tokenized_query)

    # Find indices of the top k scores
    top_indices = np.argsort(scores)[::-1][:k]
    
    # Retrieve corresponding chunks and scores
    results = []
    for idx in top_indices:
        # retain only chunks with positive BM25 scores.
        if scores[idx] <= 0:
            continue

        # Copy the corresponding chunk
        chunk = formatted_chunks[idx].copy()
        # Add its BM25 score to the dictionary
        chunk["score"] = float(scores[idx])    
        # Append the dictionary to results    
        results.append(chunk)
    
    # Return results
    return results