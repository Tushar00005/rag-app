"""
Calls an LLM (OpenAI-compatible API) to produce a grounded answer from
retrieved context chunks. The model is explicitly instructed not to use
outside knowledge and to say so when the answer isn't in the provided context.
"""
from typing import List

from openai import OpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

from app.config.settings import get_settings
from app.rag.retrieval import RetrievedChunk

settings = get_settings()

NOT_FOUND_PHRASE = "The information was not found in your uploaded documents."

SYSTEM_PROMPT = f"""You are a grounded question-answering assistant for a personal knowledge base.
Rules:
- Only answer using the provided CONTEXT. Do not use outside knowledge.
- If the answer is not contained in the CONTEXT, respond exactly with: "{NOT_FOUND_PHRASE}"
- Be concise and factual. Do not fabricate details, page numbers, or sources.
- Do not mention that you were given a context block; just answer naturally."""


class LLMServiceError(Exception):
    pass


def _get_client() -> OpenAI:
    return OpenAI(api_key=settings.LLM_API_KEY, base_url=settings.LLM_API_BASE_URL)


def _build_context(chunks: List[RetrievedChunk]) -> str:
    parts = []
    for i, c in enumerate(chunks, start=1):
        page_info = f", page {c.page_number}" if c.page_number else ""
        parts.append(f"[Source {i}: {c.filename}{page_info}]\n{c.content}")
    return "\n\n".join(parts)


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
def generate_grounded_answer(question: str, chunks: List[RetrievedChunk]) -> str:
    if not chunks:
        return NOT_FOUND_PHRASE

    context = _build_context(chunks)
    user_prompt = f"CONTEXT:\n{context}\n\nQUESTION:\n{question}"

    try:
        client = _get_client()
        response = client.chat.completions.create(
            model=settings.LLM_MODEL_NAME,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
            max_tokens=800,
        )
        return response.choices[0].message.content.strip()
    except Exception as exc:
        raise LLMServiceError(f"LLM generation failed: {exc}") from exc
