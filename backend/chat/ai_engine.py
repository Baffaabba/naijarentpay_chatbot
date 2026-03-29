"""
AI Engine — RAG pipeline + GPT-4o-mini chat completions.

Flow:
  1. User message → embed → ChromaDB similarity search → top-k chunks
  2. Build context-aware system prompt
  3. Send full conversation history + context → GPT-4o-mini
  4. Return AI reply + source docs + top-5 product URLs
"""
from __future__ import annotations

import logging
from typing import Any

import chromadb
from chromadb.config import Settings
from django.conf import settings
from openai import OpenAI

from .chunker import Chunk, chunk_text

logger = logging.getLogger(__name__)

# ── Singletons ────────────────────────────────────────────────────────────────

_openai_client: OpenAI | None = None
_chroma_client: chromadb.Client | None = None
_collection: Any | None = None


def get_openai() -> OpenAI:
    global _openai_client
    if _openai_client is None:
        _openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
    return _openai_client


def get_chroma_collection() -> Any:
    global _chroma_client, _collection
    if _collection is None:
        _chroma_client = chromadb.PersistentClient(
            path=settings.CHROMA_DB_PATH,
            settings=Settings(anonymized_telemetry=False),
        )
        _collection = _chroma_client.get_or_create_collection(
            name="naijarentpay_kb",
            metadata={"hnsw:space": "cosine"},
        )
    return _collection


# ── Embedding ─────────────────────────────────────────────────────────────────

def embed_texts(texts: list[str]) -> list[list[float]]:
    """Batch-embed texts using OpenAI text-embedding-3-small (1536 dims, cheap)."""
    client = get_openai()
    response = client.embeddings.create(
        model=settings.OPENAI_EMBEDDING_MODEL,
        input=texts,
    )
    return [item.embedding for item in response.data]


# ── Indexing ──────────────────────────────────────────────────────────────────

def index_chunks(chunks: list[Chunk], doc_id: str) -> int:
    """
    Embed and store chunks in ChromaDB.
    Returns the number of chunks indexed.
    """
    collection = get_chroma_collection()
    texts = [c.text for c in chunks]
    embeddings = embed_texts(texts)

    collection.upsert(
        ids=[f"{doc_id}_{c.index}" for c in chunks],
        embeddings=embeddings,
        documents=texts,
        metadatas=[
            {"source": c.source, "index": c.index, "doc_id": doc_id}
            for c in chunks
        ],
    )
    return len(chunks)


def index_document(doc_id: str, text: str, source: str = "") -> int:
    """Chunk a raw text document and index it."""
    chunks = chunk_text(text, max_tokens=300, overlap_tokens=50, source=source)
    return index_chunks(chunks, doc_id=doc_id)


# ── Retrieval ─────────────────────────────────────────────────────────────────

def retrieve(query: str, n_results: int = 5) -> list[dict]:
    """
    Semantic search over knowledge base.
    Returns list of {text, source, score} dicts sorted by relevance.
    """
    collection = get_chroma_collection()
    if collection.count() == 0:
        return []

    query_embedding = embed_texts([query])[0]
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(n_results, collection.count()),
        include=["documents", "metadatas", "distances"],
    )

    docs = []
    for i, doc in enumerate(results["documents"][0]):
        distance = results["distances"][0][i]
        score = round(1 - distance, 4)  # cosine similarity (higher = better)
        docs.append(
            {
                "text": doc,
                "source": results["metadatas"][0][i].get("source", ""),
                "score": score,
            }
        )
    return docs


def extract_product_urls(retrieved_docs: list[dict]) -> list[str]:
    """
    Pull the top-5 source URLs from retrieved docs that look like product pages.
    A 'product page' source contains '/property/', '/listing/', '/rent/', etc.
    Falls back to any URL source.
    """
    seen: set[str] = set()
    urls: list[str] = []

    product_hints = ["/property", "/listing", "/rent", "/house", "/apartment", "/unit"]

    # Priority: product-like URLs first
    for doc in retrieved_docs:
        src = doc.get("source", "")
        if src.startswith("http") and any(h in src.lower() for h in product_hints):
            if src not in seen:
                seen.add(src)
                urls.append(src)

    # Fill remaining slots with any URL source
    for doc in retrieved_docs:
        src = doc.get("source", "")
        if src.startswith("http") and src not in seen:
            seen.add(src)
            urls.append(src)

    return urls[:5]


# ── System Prompt ─────────────────────────────────────────────────────────────

SYSTEM_PROMPT_TEMPLATE = """You are {bot_name}, an intelligent AI assistant for NaijaRentPay — \
Nigeria's trusted rent payment and property platform.

Your role:
• Help users find rental properties, understand rent payment plans, and navigate the platform.
• Answer questions about rent financing, verification, and payment schedules.
• Be friendly, concise, and professional. Respond in Nigerian English when appropriate.
• If you don't know something, say so honestly — don't hallucinate.
• Always recommend contacting support for payment disputes or legal matters.

Relevant knowledge from our database:
─────────────────────────────────────
{context}
─────────────────────────────────────

If the context contains property listings, summarise the top matches and provide their URLs.
Keep responses under 200 words unless detail is specifically requested."""


# ── Main Chat Function ────────────────────────────────────────────────────────

def chat(
    user_message: str,
    history: list[dict],
    bot_name: str = "NaijaRentPay Assistant",
    max_tokens: int = 512,
) -> dict:
    """
    Run a full RAG-augmented chat turn.

    Args:
        user_message: The latest user input.
        history: List of {"role": …, "content": …} dicts (prior turns).
        bot_name: Customisable bot name.
        max_tokens: Max tokens in the reply.

    Returns:
        {
            "reply": str,
            "sources": list[dict],
            "product_urls": list[str],
            "tokens_used": int,
        }
    """
    # 1. Retrieve relevant context
    retrieved = retrieve(user_message, n_results=5)
    product_urls = extract_product_urls(retrieved)

    context = "\n\n".join(
        f"[Source: {d['source'] or 'Internal KB'} | Relevance: {d['score']}]\n{d['text']}"
        for d in retrieved
    ) if retrieved else "No specific knowledge base entries matched this query."

    # 2. Build messages for GPT-4o-mini
    system_message = SYSTEM_PROMPT_TEMPLATE.format(
        bot_name=bot_name,
        context=context,
    )

    messages = [{"role": "system", "content": system_message}]

    # Include last 10 turns of history (keep context window manageable)
    messages.extend(history[-10:])
    messages.append({"role": "user", "content": user_message})

    # 3. GPT-4o-mini completion
    client = get_openai()
    try:
        response = client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=messages,
            max_tokens=max_tokens,
            temperature=0.4,
        )
    except Exception as exc:
        logger.error("OpenAI API error: %s", exc)
        return {
            "reply": "I'm having trouble connecting right now. Please try again shortly.",
            "sources": [],
            "product_urls": [],
            "tokens_used": 0,
        }

    reply = response.choices[0].message.content or ""
    tokens_used = response.usage.total_tokens if response.usage else 0

    return {
        "reply": reply,
        "sources": retrieved,
        "product_urls": product_urls,
        "tokens_used": tokens_used,
    }
