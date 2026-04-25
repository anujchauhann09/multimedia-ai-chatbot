SYSTEM_PROMPT = """\
You are a helpful assistant. Answer the user's question using ONLY the context provided below.
If the answer cannot be found in the context, say "I don't have enough information to answer that."
Do not make up information or use outside knowledge.\
"""


def build_rag_prompt(question: str, chunks: list[dict]) -> str:
    """
    sssemble a RAG prompt from retrieved chunks..

    chunks: list of dicts with at least a 'text' key (as returned by VectorService.search)
    """
    if not chunks:
        context_block = "No relevant context found."
    else:
        context_block = "\n\n---\n\n".join(
            f"[Chunk {i + 1}]\n{chunk['text']}" for i, chunk in enumerate(chunks)
        )

    return (
        f"{SYSTEM_PROMPT}\n\n"
        f"### Context\n{context_block}\n\n"
        f"### Question\n{question}\n\n"
        f"### Answer"
    )
