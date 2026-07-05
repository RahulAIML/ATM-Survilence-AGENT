"""SOP knowledge base (RAG).

Primary store: ChromaDB persistent collection with default embeddings.
Fallback: keyword scoring, so retrieval always works even without chromadb.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

from app.core.config import settings

logger = logging.getLogger(__name__)


class KnowledgeBase:
    def __init__(self) -> None:
        self._collection = None
        self._docs: dict[str, str] = {}  # doc_id -> content (fallback store)
        self._backend = "keyword"

    def load(self) -> None:
        sop_dir = Path(settings.SOP_DIR)
        for path in sorted(sop_dir.glob("*.md")):
            self._docs[path.stem] = path.read_text(encoding="utf-8")
        logger.info("Loaded %d SOP documents", len(self._docs))

        try:
            import chromadb

            client = chromadb.PersistentClient(path=settings.CHROMA_DIR)
            self._collection = client.get_or_create_collection("awarex_sops")
            existing = set(self._collection.get()["ids"])
            new_ids = [k for k in self._docs if k not in existing]
            if new_ids:
                self._collection.add(
                    ids=new_ids,
                    documents=[self._docs[k] for k in new_ids],
                    metadatas=[{"name": k} for k in new_ids],
                )
            self._backend = "chromadb"
            logger.info("ChromaDB knowledge base ready (%d docs)", len(self._docs))
        except Exception as exc:  # noqa: BLE001 — fall back to keyword search
            logger.warning("ChromaDB unavailable (%s) — using keyword retrieval", exc)

    @property
    def backend(self) -> str:
        return self._backend

    def retrieve(self, query: str, k: int = 2) -> list[dict]:
        """Return the top-k relevant SOPs: [{"name", "content", "score"}]."""
        if not self._docs:
            return []
        if self._collection is not None:
            try:
                res = self._collection.query(query_texts=[query], n_results=min(k, len(self._docs)))
                return [
                    {"name": meta["name"], "content": doc, "score": round(1 - dist, 3)}
                    for doc, meta, dist in zip(
                        res["documents"][0], res["metadatas"][0], res["distances"][0]
                    )
                ]
            except Exception as exc:  # noqa: BLE001
                logger.warning("Chroma query failed (%s) — keyword fallback", exc)
        return self._keyword_retrieve(query, k)

    def _keyword_retrieve(self, query: str, k: int) -> list[dict]:
        terms = set(re.findall(r"[a-z]{3,}", query.lower()))
        scored = []
        for name, content in self._docs.items():
            lower = content.lower()
            score = sum(lower.count(t) for t in terms)
            score += sum(3 for t in terms if t in name)
            if score > 0:
                scored.append({"name": name, "content": content, "score": score})
        scored.sort(key=lambda d: -d["score"])
        return scored[:k]


knowledge_base = KnowledgeBase()
