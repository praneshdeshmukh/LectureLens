import json
from utils import llm_provider


def build_rewrite_prompt(query):

    return f"""
You are a search query rewriting assistant
for an educational lecture retrieval system.

Rewrite the given query to improve retrieval
from technical lecture transcripts.

Rules:
- Preserve the original meaning.
- Use relevant technical terminology.
- Expand abbreviations when appropriate.
- Remove unnecessary conversational words.
- Do not answer the question.
- Do not introduce unsupported assumptions.
- Keep the rewritten query concise.

Return only a JSON object with the key
"rewritten_query".

Original query:
{query}
"""

def rewrite_query(query):

    # Generate rewriting prompt
    prompt = build_rewrite_prompt(query)

    # Invoke Ollama
    response = llm_provider.chat(
        model="qwen2.5:3b",
        messages=[
            {
                "role": "system",
                "content": (
                    "Rewrite search queries for improved "
                    "information retrieval. Return only JSON."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        format="json",
        options={
            "temperature": 0,
            "num_predict": 100
        }
    )

    # Extract response content
    content = response["message"]["content"]

    # Convert JSON into Python dictionary
    try:
        data = json.loads(content)

    except json.JSONDecodeError:
        return query

    # Validate response
    if not isinstance(data, dict):
        return query

    rewritten_query = data.get("rewritten_query", "")

    if not isinstance(rewritten_query, str):
        return query

    rewritten_query = rewritten_query.strip()

    # Fall back to original query if empty
    if not rewritten_query:
        return query

    return rewritten_query


if __name__ == "__main__":

    queries = [
        "How does the model know which words are important?",
        "Why do we hide future words during training?",
        "How does an LLM guess the next word?",
        "Explain K-means clustering",
        "What is the difference between CNN and RNN?",
        "How does the model understand the meaning of a word?"
    ]

    for query in queries:

        rewritten_query = rewrite_query(query)

        print("Original:", query)
        print("Rewritten:", rewritten_query)
        print("-" * 60)