import json
import logging
import math
import re
from collections import Counter
from pathlib import Path
from typing import Optional

from chunker import chunk_text, make_chunk_id
from config import ModelConfig, RagConfig
from document_loader import iter_document_paths, load_documents
from llm_client import QwenEmbeddingClient


logger = logging.getLogger(__name__)


class LocalHybridRetriever:
    def __init__(self, model_config: ModelConfig, rag_config: RagConfig):
        self.model_config = model_config
        self.rag_config = rag_config
        self.embedding_client = QwenEmbeddingClient(model_config)
        self.records: list[dict] = []
        self.idf: dict[str, float] = {}
        self.avg_doc_len = 0.0
        self.load_or_build()

    def load_or_build(self) -> None:
        docs_signature = self._docs_signature(self.rag_config.docs_dir)
        cached = self._load_cache()
        if cached and cached.get("docs_signature") == docs_signature:
            self.records = cached["records"]
            self._prepare_keyword_stats()
            logger.info("Loaded local retrieval index from %s", self.rag_config.index_path)
            return

        logger.info("Building local retrieval index from %s", self.rag_config.docs_dir)
        paths = iter_document_paths(self.rag_config.docs_dir)
        documents = load_documents(paths)
        records = []
        for document in documents:
            chunks = chunk_text(
                document["content"],
                chunk_size=self.rag_config.chunk_size,
                overlap=self.rag_config.chunk_overlap,
            )
            for index, content in enumerate(chunks, start=1):
                records.append(
                    {
                        "id": make_chunk_id(document["source"], content),
                        "source": document["source"],
                        "path": document["path"],
                        "chunk_index": index,
                        "content": content,
                        "embedding": None,
                    }
                )

        embeddings = self.embedding_client.embed_texts([item["content"] for item in records])
        for record, embedding in zip(records, embeddings):
            record["embedding"] = embedding

        self.records = records
        self._prepare_keyword_stats()
        self._save_cache({"docs_signature": docs_signature, "records": self.records})
        logger.info("Built local retrieval index with %s chunks.", len(self.records))

    def search(self, query: str) -> list[dict]:
        if not self.records:
            return []

        query_embedding = self.embedding_client.embed_query(query)
        semantic_scores = [
            cosine_similarity(query_embedding, item["embedding"]) for item in self.records
        ]
        keyword_scores = self._bm25_scores(query)
        normalized_keyword_scores = normalize_scores(keyword_scores)

        scored = []
        for item, semantic_score, keyword_score in zip(
            self.records,
            semantic_scores,
            normalized_keyword_scores,
        ):
            final_score = (
                self.rag_config.semantic_weight * semantic_score
                + self.rag_config.keyword_weight * keyword_score
            )
            scored.append(
                {
                    "source": item["source"],
                    "path": item["path"],
                    "chunk_index": item["chunk_index"],
                    "content": item["content"],
                    "semantic_score": semantic_score,
                    "keyword_score": keyword_score,
                    "score": final_score,
                }
            )

        scored.sort(key=lambda item: item["score"], reverse=True)
        selected = []
        used_chars = 0
        for item in scored:
            if used_chars + len(item["content"]) > self.rag_config.max_context_chars:
                break
            selected.append(item)
            used_chars += len(item["content"])
            if len(selected) >= self.rag_config.search_size:
                break
        return selected

    def _prepare_keyword_stats(self) -> None:
        tokenized = [tokenize(item["content"]) for item in self.records]
        doc_count = len(tokenized)
        doc_freq = Counter()
        total_len = 0
        for tokens in tokenized:
            total_len += len(tokens)
            doc_freq.update(set(tokens))

        self.avg_doc_len = total_len / doc_count if doc_count else 0
        self.idf = {
            token: math.log(1 + (doc_count - freq + 0.5) / (freq + 0.5))
            for token, freq in doc_freq.items()
        }

    def _bm25_scores(self, query: str) -> list[float]:
        query_tokens = tokenize(query)
        if not query_tokens:
            return [0.0 for _ in self.records]

        k1 = 1.5
        b = 0.75
        scores = []
        for item in self.records:
            doc_tokens = tokenize(item["content"])
            frequencies = Counter(doc_tokens)
            doc_len = len(doc_tokens)
            score = 0.0
            for token in query_tokens:
                if token not in frequencies:
                    continue
                idf = self.idf.get(token, 0.0)
                freq = frequencies[token]
                denom = freq + k1 * (1 - b + b * doc_len / (self.avg_doc_len or 1))
                score += idf * (freq * (k1 + 1) / denom)
            scores.append(score)
        return scores

    def _load_cache(self) -> Optional[dict]:
        if not self.rag_config.index_path.exists():
            return None
        try:
            return json.loads(self.rag_config.index_path.read_text(encoding="utf-8"))
        except Exception as exc:
            logger.warning("Failed to load local index cache: %s", exc)
            return None

    def _save_cache(self, data: dict) -> None:
        self.rag_config.index_path.write_text(
            json.dumps(data, ensure_ascii=False),
            encoding="utf-8",
        )

    def _docs_signature(self, docs_dir: Path) -> list[dict]:
        paths = iter_document_paths(docs_dir)
        return [
            {
                "path": str(path.resolve()),
                "mtime": path.stat().st_mtime,
                "size": path.stat().st_size,
            }
            for path in paths
        ]


def tokenize(text: str) -> list[str]:
    return re.findall(r"[\u4e00-\u9fff]{2,}|[A-Za-z0-9_]+", text.lower())


def cosine_similarity(left: list[float], right: list[float]) -> float:
    if not left or not right:
        return 0.0
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(a * a for a in left))
    right_norm = math.sqrt(sum(b * b for b in right))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return dot / (left_norm * right_norm)


def normalize_scores(scores: list[float]) -> list[float]:
    if not scores:
        return []
    min_score = min(scores)
    max_score = max(scores)
    if max_score == min_score:
        return [0.0 for _ in scores]
    return [(score - min_score) / (max_score - min_score) for score in scores]
