import json
from utils import llm_provider

from retrieval.hybrid_retriever import hybrid_search
from retrieval.reranker import rerank_chunks

def decompose_comparison_query(query):

    prompt = f"""
    Extract exactly two concepts being compared.

    Rules:
    - Return only concept names.
    - Do not generate questions.
    - Do not explain anything.
    - Do not introduce additional context.
    - Preserve the original terminology.
    - Restore shared nouns where necessary.

    Examples:

    Input: CNN vs RNN
    Output: {{"concepts": ["CNN", "RNN"]}}

    Input: Difference between precision and recall
    Output: {{"concepts": ["precision", "recall"]}}

    Input: Compare input and output layers
    Output: {{"concepts": ["input layers", "output layers"]}}

    Now extract concepts from this question:

    {query}

    Return only valid JSON.
    """

    response = llm_provider.chat(
        model="qwen2.5:3b",
        messages=[
            {
                "role": "system",
                "content": "You extract concepts from comparison questions."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        format="json",
        options={"temperature": 0}
    )

    try:
        data = json.loads(response["message"]["content"])

        if not isinstance(data, dict):
            return [query]

        concepts = data.get("concepts", [])

        if not isinstance(concepts, list) or len(concepts) != 2:
            return [query]

        if not all(isinstance(c, str) and c.strip() for c in concepts):
            return [query]

        concepts = [c.strip() for c in concepts]

        if concepts[0].lower() == concepts[1].lower():
            return [query]

        subqueries = []

        for concept in concepts:
            subqueries.append(f"Explain {concept}")

        return subqueries

    except json.JSONDecodeError:
        return [query]

def comparison_search(query, index, bm25,
                      formatted_chunks, top_k=2, subqueries=None):

    # Decompose original query
    if subqueries is None:
        subqueries = decompose_comparison_query(query)

    print("Subqueries:", subqueries)

    combined_results = []
    seen_ids = set()

    for subquery in subqueries:

        # Perform hybrid retrieval
        candidates = hybrid_search(
            subquery,
            index,
            bm25,
            formatted_chunks,
            candidate_k=10,
            top_k=10
        )

        # Rerank candidates
        results = rerank_chunks(
            subquery,
            candidates,
            top_k=top_k
        )

        # Remove duplicate chunks
        for chunk in results:

            chunk_id = chunk["chunk_id"]

            if chunk_id not in seen_ids:

                combined_results.append(chunk)
                seen_ids.add(chunk_id)

    return combined_results

if __name__ == "__main__":

    queries = [
        "What is the difference between query and key vectors?",
        "Compare self-attention and multi-head attention.",
        "CNN vs RNN",
        "How does supervised learning differ from unsupervised learning?"
    ]

    for query in queries:

        subqueries = decompose_comparison_query(query)

        print("Original question:", query)
        print("Subqueries:", subqueries)
        print("-" * 60)