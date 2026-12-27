"""RAG over data/faq.md: find the 3 best chunks, then let the LLM answer only from them.

Search is hybrid: keyword search (BM25) catches exact words such as "UPI", and vector search
catches the same meaning in other words. The two rankings are merged with reciprocal rank fusion.
There are only about 13 chunks, so the index lives in memory; no vector database is needed.
"""

import re
from functools import cache

from langchain_core.vectorstores import InMemoryVectorStore
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from rank_bm25 import BM25Okapi

from voice_agent import config, llm


@cache
def load_chunks() -> list[str]:
    """One chunk per '## ' section, heading included."""
    text = (config.ROOT / "data" / "faq.md").read_text(encoding="utf-8")
    return [part.strip() for part in text.split("\n## ")[1:]]


@cache
def _bm25() -> BM25Okapi:
    return BM25Okapi([_words(c) for c in load_chunks()])


@cache
def _vectors() -> InMemoryVectorStore:
    store = InMemoryVectorStore(GoogleGenerativeAIEmbeddings(
        model="gemini-embedding-001", google_api_key=config.GOOGLE_API_KEY))
    store.add_texts(load_chunks())
    return store


def _words(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


def search(question: str, k: int = 3) -> list[str]:
    chunks = load_chunks()
    scores = _bm25().get_scores(_words(question))
    rankings = [sorted(chunks, key=lambda c: -scores[chunks.index(c)])]
    if config.LLM_MODE != "offline":
        rankings.append([d.page_content for d in _vectors().similarity_search(question, k=len(chunks))])
    # Reciprocal rank fusion: a chunk scores 1/(60 + its place) in each list.
    fused = {c: sum(1 / (60 + r.index(c)) for r in rankings) for c in chunks}
    return sorted(chunks, key=lambda c: -fused[c])[:k]


def answer_question(question: str, visit: dict, problem: str | None) -> dict:
    chunks = search(question)
    result = llm.answer_from_faq(question, chunks, visit, problem)
    return {"question": question, "found": result.found, "answer": result.answer if result.found else None,
            "searched": [c.split("\n")[0] for c in chunks]}
