import re

from utils import llm_provider
import json

from routing.router_prompt import build_router_prompt

def rule_based_router(query):

    query = query.lower().strip()

    # Detect time range
    time_pattern = r"\b\d{1,2}:\d{2}\s*(?:to|-)\s*\d{1,2}:\d{2}\b"

    if re.search(time_pattern, query):
        return "time_range"

    # Detect summary
    summary_keywords = [
        "summarize",
        "summarise",
        "summary",
        "key takeaways",
        "overview"
    ]

    if any(word in query for word in summary_keywords):
        return "summary"

    # Detect comparison
    comparison_keywords = [
        "difference between",
        "compare",
        "versus",
        "different from",
        "distinguish between"
    ]

    if any(word in query for word in comparison_keywords):
        return "comparison"

    if re.search(r"\bvs\b", query):
        return "comparison"

    # Detect timestamp
    timestamp_keywords = [
        "when does",
        "when did",
        "at what point",
        "at what time",
        "timestamp",
        "at which point"
    ]

    if any(word in query for word in timestamp_keywords):
        return "timestamp"

    # Short definition requests only. Leave ambiguous intents to Ollama.
    if (re.fullmatch(r"(?:what is|what are|define) [\w -]{1,80}\??", query)
            and not re.search(
                r"\b(and|or|between|differences?|differs?|compared|comparison|"
                r"similarities|time|minute|second|when|where|part|point|section|"
                r"video|lecture|gist|main|takeaways?|recap|outline|covered|"
                r"explained|discussed|shown|times?|versus)\b|\d", query)):
        return "conceptual"

    # Return None if no rule matches
    return None


def llm_based_router(query):

    # Generate routing prompt
    prompt = build_router_prompt(query)

    # Invoke Ollama with JSON output
    response = llm_provider.chat(
        model="qwen2.5:3b",
        messages=[
            {
                "role": "system",
                "content": "You are a query classification assistant."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        format="json",
        options={"temperature": 0}
    )

    # Extract response content
    content = response["message"]["content"]

    # Convert JSON into Python dictionary
    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        return "conceptual"

    # Extract category
    if not isinstance(data, dict):
        return "conceptual"

    category = data.get("category", "")

    # Validate category
    valid_categories = [
        "conceptual",
        "summary",
        "comparison",
        "timestamp",
        "time_range"
    ]

    if not isinstance(category, str):
        return "conceptual"

    category = category.lower().strip()

    if category not in valid_categories:
        return "conceptual"

    # Return category
    return category

def route_query(query):

    # Try rule-based routing first
    category = rule_based_router(query)

    if category is not None:
        return category

    # Fall back to LLM-based routing
    return llm_based_router(query)

if __name__ == "__main__":

    queries = [
        "What is attention?",
        "Summarize the entire lecture",
        "Give me the gist of this video",
        "How do CNN and RNN differ?",
        "Where in the lecture is masking explained?",
        "Explain from 10:30 to 15:45",
        "LSTM vs GRU"
    ]

    for query in queries:
        print(query, "->", route_query(query))
