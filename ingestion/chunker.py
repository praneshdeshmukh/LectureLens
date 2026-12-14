def create_chunks(snippets, max_size=1000, overlap_size=200):
    chunks = []
    current_chunk = []
    current_size = 0

    for snippet in snippets:
        snippet_size = len(snippet["text"])

        space = 1 if current_chunk else 0

        # Check whether adding this snippet exceeds max_size        
        if current_chunk and current_size + snippet_size + space > max_size:
            chunks.append(current_chunk)

            available_space = max_size - snippet_size - 1
            allowed_overlap = max(0, min(overlap_size, available_space))

            current_chunk, current_size = get_overlap(
                current_chunk, allowed_overlap
            )

        space = 1 if current_chunk else 0
        # Add the incoming snippet
        current_chunk.append(snippet)
        # Update current_size
        current_size = current_size + snippet_size + space

    if current_chunk:
        chunks.append(current_chunk)
    
    return chunks

def format_chunks(chunks):
    formatted_chunks = []

    for i, chunk in enumerate(chunks):
        # Create a dictionary
        chunk_data = {
            "chunk_id" : i,
            "video_id" : chunk[0]["video_id"],
            "text" : 	" ".join(s["text"] for s in chunk),
            "start_time" : chunk[0]["start_time"],
            "end_time" : max(s["end_time"] for s in chunk)
        }
        # Append it to formatted_chunks
        formatted_chunks.append(chunk_data)

    return formatted_chunks


def get_overlap(current_chunk, overlap_size):
    overlap = []
    size = 0

    for snippet in reversed(current_chunk):
        # Calculate snippet size
        snippet_size = len(snippet["text"])

        space = 1 if overlap else 0
        # Check whether it fits within overlap_size
        if snippet_size + size + space <=  overlap_size:
            # Store the snippet
            overlap.append(snippet)
            
            # Update size
            size = size + snippet_size + space
        else :
            break

    overlap.reverse()
    return overlap, size