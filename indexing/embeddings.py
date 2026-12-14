from sentence_transformers import SentenceTransformer

model = SentenceTransformer(
    "sentence-transformers/all-MiniLM-L6-v2"
)


def generate_embeddings(formatted_chunks):
    texts = []

    # Extract text from each dictionary
    for  chunk in formatted_chunks:
        text =  chunk["text"]
        texts.append(text)
    # Generate normalized embeddings
    embeddings = model.encode(texts, normalize_embeddings=True)
    # Return embeddings
    return embeddings

def generate_query_embedding(query):

    # Generate normalized query embedding
    query_embedding = model.encode([query], normalize_embeddings=True)

    # Return embedding
    return query_embedding