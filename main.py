from ingestion.transcript_loader import load_transcript
from ingestion.chunker import create_chunks, format_chunks
from indexing.embeddings import generate_embeddings
from indexing.vector_store import (
    create_index,
    save_index,
    load_index,
    index_exists
)
from retrieval.sparse_retriever import create_bm25_index
from retrieval.hybrid_retriever import hybrid_search
from retrieval.reranker import rerank_chunks
from generation.context_builder import build_context
from generation.context_builder import build_context
from generation.prompt import build_prompt
from generation.generator import generate_answer
from generation.citations import (
    validate_citations,
    generate_citation_links,
    replace_citations
)
from utils.url_parser import extract_video_id
from routing.query_router import route_query
from retrieval.time_retriever import time_range_search
from retrieval.time_retriever import (
    time_range_search,
    timestamp_search
)
from retrieval.comparison_retriever import comparison_search
from generation.prompt import (
    build_prompt,
    build_comparison_prompt
)
from generation.generator import (
    generate_answer,
    regenerate_answer
)

from generation.summarizer import summarize_lecture
from corrective.corrective_retriever import corrective_retrieval

from retrieval.comparison_retriever import (
    comparison_search,
    decompose_comparison_query
)


try:
    url = input("Enter YouTube video URL: ")
    video_id = extract_video_id(url)

    if index_exists(video_id):
        print("Loading existing index...")

        # Load index and formatted chunks
        index, formatted_chunks = load_index(video_id)

    else:
        print("Creating new index...")

        # Fetch transcript
        snippets = load_transcript(video_id)
        # Create chunks
        chunks = create_chunks(snippets, max_size=1000, overlap_size=200)
        # Format chunks
        formatted_chunks = format_chunks(chunks)
        # Generate embeddings
        embeddings = generate_embeddings(formatted_chunks)
        # Create FAISS index
        index = create_index(embeddings)
        # Save index and formatted chunks
        save_index(index, formatted_chunks, video_id)

    # Perform semantic search

    # Create BM25 index only once
    bm25 = create_bm25_index(formatted_chunks)

    while True:

        query = input("\nEnter your question: ").strip()

        if query.lower() in ["exit", "quit"]:
            print("Goodbye!")
            break

        if not query:
            print("Please enter a valid question.")
            continue

        # Identify query category
        category = route_query(query)

        print("Query category:", category)

        if category == "summary":

            summaries = summarize_lecture(formatted_chunks)

            print("\nLECTURE SUMMARY")
            print("=" * 60)

            for i, section in enumerate(summaries, start=1):

                start = int(section["start_time"])
                end = int(section["end_time"])

                start_time = f"{start // 60:02d}:{start % 60:02d}"
                end_time = f"{end // 60:02d}:{end % 60:02d}"

                print(f"\nSection {i}: {start_time} - {end_time}")

                print(section["summary"])

                print("\nWatch:", section["url"])

                print("-" * 60)

            continue

        # Timestamp-specific retrieval
        if category == "timestamp":

            timestamp_results = timestamp_search(
                query,
                index,
                bm25,
                formatted_chunks,
                top_k=3
            )

            if not timestamp_results:
                print("No matching lecture segments found.")
                continue

            print("\nPotentially relevant lecture segments:\n")

            for i, result in enumerate(timestamp_results, start=1):

                print(f"{i}. {result['start']} - {result['end']}")
                print("Text:", result["text"][:150])
                print("Watch:", result["url"])
                print("-" * 60)

            continue
       
        # Initialize subqueries for each question
        subqueries = None

        # Time-range retrieval
        if category == "time_range":

            try:
                results = time_range_search(
                    query,
                    formatted_chunks
                )

            except ValueError as e:
                print(e)
                continue

        # Comparison retrieval
        elif category == "comparison":

            subqueries = decompose_comparison_query(query)

            results = comparison_search(
                query,
                index,
                bm25,
                formatted_chunks,
                top_k=2,
                subqueries=subqueries
            )

        # Conceptual retrieval
        else:

            candidate_chunks = hybrid_search(
                query,
                index,
                bm25,
                formatted_chunks,
                candidate_k=10,
                top_k=10
            )

            results = rerank_chunks(
                query,
                candidate_chunks,
                top_k=3
            )

        # Corrective retrieval
        if category in ["conceptual", "comparison"]:

            try:
                results = corrective_retrieval(
                    query,
                    results,
                    index,
                    bm25,
                    formatted_chunks,
                    subqueries
                )

            except ValueError as e:
                print("Evidence evaluation failed:", e)
                continue

        # Handle insufficient evidence
        if not results:

            print("\nFinal Answer:")
            print(
                "I could not find enough information "
                "in the retrieved lecture content."
            )

            print("-" * 60)
            continue

        # Build context
        context = build_context(results)

        # Build context
        context = build_context(results)

        # Select prompt based on query category
        if category == "comparison":

            prompt = build_comparison_prompt(query, context)

        else:

            prompt = build_prompt(query, context)

        # Generate answer
        answer = generate_answer(prompt)

        fallback = (
            "I could not find enough information "
            "in the retrieved lecture content."
        )

        # Check whether the model explicitly refused
        # Detect explicit refusal
        refused = answer.strip().lower().startswith(
            "i could not find enough information"
        )

        # Validate citations
        valid_citations, invalid_citations = validate_citations(
            answer, results
        )

        # Retry once for missing citations, invalid
        # citations or refusal after evidence acceptance
        if refused or not valid_citations or invalid_citations:

            if refused:
                print("\nGeneration refused. Retrying...")
            else:
                print("\nCitation validation failed. Regenerating...")

            answer = regenerate_answer(prompt)

            valid_citations, invalid_citations = validate_citations(
                answer, results
            )

            refused = answer.strip().lower().startswith(
                "i could not find enough information"
            )

        # Final validation
        # Final validation
        if refused or not valid_citations or invalid_citations:

            print("\nFinal Answer:")
            print(fallback)
            print("-" * 60)
            continue

        # Generate timestamp links
        citation_links = generate_citation_links(
            valid_citations, results
        )

        # Replace citations with hyperlinks
        final_answer = replace_citations(
            answer, citation_links
        )

        # Display answer
        print("\nFinal Answer:")
        print(final_answer)
        print("-" * 60)

except ValueError as e:
    print(e)

    