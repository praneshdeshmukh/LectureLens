from utils import llm_provider

def generate_answer(prompt):

    # Pass the prompt to Ollama
    response = llm_provider.chat(
        model="qwen2.5:3b",
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a grounded lecture assistant. "
                    "Cite every factual claim using [Source N]. "
                    "Use only the supplied lecture excerpts."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        keep_alive="15m",
        options={
            "temperature": 0,
            "num_predict": 512,
            "num_ctx": 4096
        }
    )

    # print(response["message"]["content"])

    # Extract the generated answer
    answer = response["message"]["content"]
    
    # Return the answer
    return answer

def regenerate_answer(prompt):

    retry_prompt = f"""
{prompt}

IMPORTANT CITATION REQUIREMENTS:

Generate a fresh answer using only the supplied sources.

Every factual sentence must end with a citation
in the exact format [Source N].

Example citation format:

The model assigns probabilities to possible
next words. [Source 1]

Use only source numbers available in the context.
Do not copy the example.
Do not invent facts or citations.

If sufficient evidence is unavailable, respond:
I could not find enough information in the retrieved lecture content.

Keep the answer under 120 words.
"""

    return generate_answer(retry_prompt)
