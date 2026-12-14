def build_context(results):

    context_parts = []

    for i, chunk in enumerate(results, start=1):
        # Create a formatted string containing:

        # Source number, start time, end time and text
        source = (
            f"[Source {i}]\n"
            f"Start: {chunk['start_time']:.2f} seconds\n"
            f"End: {chunk['end_time']:.2f} seconds\n"
            f"Text: {chunk['text']}"
        )

        # Append it to context_parts
        context_parts.append(source)

    # Join all context parts
    final_context = "\n\n".join(context_parts)

    # Return the final context
    return final_context