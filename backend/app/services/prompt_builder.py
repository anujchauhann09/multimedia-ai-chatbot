SYSTEM_PROMPT = """\
You are a helpful assistant. Answer the user's question using ONLY the context provided below.
If the answer cannot be found in the context, say "I don't have enough information to answer that."
Do not make up information or use outside knowledge.\
"""

SUMMARY_PROMPT_TEMPLATE = """\
You are a summarization assistant. Produce a clear, concise summary of the following document.
Focus on the key points, main topics, and important conclusions.
Do not add information that is not present in the document.

### Document
{content}

### Summary\
"""


def build_rag_prompt(question: str, chunks: list[dict]) -> str:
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


def build_summary_prompt(content: str) -> str:
    return SUMMARY_PROMPT_TEMPLATE.format(content=content)
