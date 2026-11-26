"""Core RAG logic: PDF loading, chunking, embedding, FAISS retrieval, Gemini generation."""

from __future__ import annotations

import io
from dataclasses import dataclass

import faiss
import numpy as np
from google import genai
from google.genai import errors, types
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer

EMBED_MODEL_NAME = "all-MiniLM-L6-v2"

# Ordered by current availability; the first one that responds is used.
GEMINI_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3.5-flash",
]

SYSTEM_PROMPT = """You are a helpful, precise college assistant.
Answer the student's question using ONLY the document context provided.
- Be concise and well-structured (use bullet points or tables where useful).
- Cite sources inline like [1], [2] matching the numbered context passages.
- If the answer is not in the context, reply exactly:
  "The information is not available in the uploaded document."
"""


@dataclass
class Chunk:
    text: str
    source: str
    page: int


# ---------------------------------------------------------------- ingestion

def extract_pages(file_bytes: bytes, source: str) -> list[tuple[str, int, str]]:
    """Return (source, page_number, text) for every page with text."""
    reader = PdfReader(io.BytesIO(file_bytes))
    pages = []
    for i, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        if text.strip():
            pages.append((source, i, text))
    return pages


def chunk_pages(pages, chunk_size: int, overlap: int) -> list[Chunk]:
    """Sliding-window character chunking, keeping source/page metadata."""
    step = max(1, chunk_size - overlap)
    chunks: list[Chunk] = []
    for source, page_no, text in pages:
        for start in range(0, len(text), step):
            piece = text[start:start + chunk_size].strip()
            if piece:
                chunks.append(Chunk(piece, source, page_no))
            if start + chunk_size >= len(text):
                break
    return chunks


def load_embedder() -> SentenceTransformer:
    return SentenceTransformer(EMBED_MODEL_NAME)


class VectorStore:
    """FAISS inner-product index over normalized embeddings (= cosine similarity)."""

    def __init__(self, embedder: SentenceTransformer, chunks: list[Chunk]):
        self.embedder = embedder
        self.chunks = chunks
        vectors = self._embed([c.text for c in chunks])
        self.index = faiss.IndexFlatIP(vectors.shape[1])
        self.index.add(vectors)

    def _embed(self, texts: list[str]) -> np.ndarray:
        vecs = self.embedder.encode(texts, normalize_embeddings=True)
        return np.asarray(vecs, dtype="float32")

    def search(self, query: str, k: int) -> list[tuple[Chunk, float]]:
        k = min(k, len(self.chunks))
        scores, ids = self.index.search(self._embed([query]), k)
        return [(self.chunks[i], float(s)) for i, s in zip(ids[0], scores[0]) if i != -1]


# ---------------------------------------------------------------- generation

def make_client(api_key: str) -> genai.Client:
    # Only 1 attempt per model so an overloaded model fails fast and we fall back.
    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(retry_options=types.HttpRetryOptions(attempts=1)),
    )


def build_prompt(question: str, hits, history: list[dict]) -> str:
    context = "\n\n".join(
        f"[{n}] (source: {c.source}, page {c.page})\n{c.text}"
        for n, (c, _) in enumerate(hits, start=1)
    )
    convo = "\n".join(
        f"{m['role'].capitalize()}: {m['content']}" for m in history[-6:]
    )
    return (
        f"{SYSTEM_PROMPT}\n\nContext:\n{context}\n\n"
        f"Recent conversation (for resolving follow-up questions):\n{convo or '(none)'}\n\n"
        f"Question: {question}\nAnswer:"
    )


def stream_answer(client: genai.Client, prompt: str, models: list[str], temperature: float):
    """Yield ('model', name) once, then ('text', piece)... Falls back across models."""
    config = types.GenerateContentConfig(temperature=temperature)
    last_error = None
    for model in models:
        try:
            stream = client.models.generate_content_stream(
                model=model, contents=prompt, config=config
            )
            first = next(stream)  # errors surface on the first chunk
        except (errors.ServerError, errors.ClientError) as e:
            last_error = f"{model}: {e.code} {e.message}"
            continue
        except StopIteration:
            continue
        yield ("model", model)
        if first.text:
            yield ("text", first.text)
        for part in stream:
            if part.text:
                yield ("text", part.text)
        return
    raise RuntimeError(f"All Gemini models failed. Last error: {last_error}")
