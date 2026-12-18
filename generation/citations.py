import re

def extract_citations(answer):
    citations = re.findall(r"\[Source (\d+)\]", answer)
    return citations

def validate_citations(answer, results):

    citations = extract_citations(answer)

    valid_citations = []
    invalid_citations = []

    for citation in citations:

        # Convert citation to integer
        sourceNo = int(citation)
        # Check whether the source number exists
        if 1<= sourceNo <= len(results):
            # Append to the appropriate list
            valid_citations.append(sourceNo)
        else:
            invalid_citations.append(sourceNo)

    return valid_citations, invalid_citations

def generate_citation_links(valid_citations, results):

    citation_links = {}

    for source_number in valid_citations:

        # Retrieve corresponding chunk
        chunk = results[source_number-1]
        # Extract video_id and start_time
        video_id = chunk['video_id']
        start_time = chunk['start_time']
        # Generate YouTube URL
        url = f"https://www.youtube.com/watch?v={video_id}&t={int(start_time)}s"
        # Store URL against source_number in dictionary
        citation_links[source_number] = url
    return citation_links

def replace_citations(answer, citation_links):

    for source_number, url in citation_links.items():

        # Construct original citation
        original = f"[Source {source_number}]"
        # Construct Markdown hyperlink
        replacement = f"[Source {source_number}]({url})"
        # Replace original citation in answer
        answer = answer.replace(original, replacement)
    return answer

def normalize_citations(text):
    # Accept grouped references, then validate each number independently.
    return re.sub(r"\[Sources?\s+\d+(?:\s*,\s*(?:Source\s+)?\d+)*\]",
                  lambda match: " ".join("[Source " + n + "]" for n in re.findall(r"\d+", match[0])),
                  text, flags=re.I)
