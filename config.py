import os
from dataclasses import dataclass
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent


@dataclass(frozen=True)
class ModelConfig:
    api_key: str = os.getenv("DASHSCOPE_API_KEY", "")
    base_url: str = os.getenv(
        "DASHSCOPE_BASE_URL",
        "https://dashscope.aliyuncs.com/compatible-mode/v1",
    )
    chat_model: str = os.getenv("QWEN_CHAT_MODEL", "qwen-max")
    temperature: float = float(os.getenv("QWEN_TEMPERATURE", "0.2"))
    top_p: float = float(os.getenv("QWEN_TOP_P", "0.8"))
    embedding_model: str = os.getenv("QWEN_EMBEDDING_MODEL", "text-embedding-v4")
    embedding_dimensions: int = int(os.getenv("QWEN_EMBEDDING_DIMENSIONS", "1024"))


@dataclass(frozen=True)
class RagConfig:
    docs_dir: Path = Path(os.getenv("DOCS_DIR", str(BASE_DIR / "docs")))
    chunk_size: int = int(os.getenv("RAG_CHUNK_SIZE", "500"))
    chunk_overlap: int = int(os.getenv("RAG_CHUNK_OVERLAP", "80"))
    search_size: int = int(os.getenv("RAG_SEARCH_SIZE", "5"))
    max_context_chars: int = int(os.getenv("RAG_MAX_CONTEXT_CHARS", "12000"))
    index_path: Path = Path(os.getenv("LOCAL_INDEX_PATH", str(BASE_DIR / "local_index.json")))
    semantic_weight: float = float(os.getenv("RAG_SEMANTIC_WEIGHT", "0.75"))
    keyword_weight: float = float(os.getenv("RAG_KEYWORD_WEIGHT", "0.25"))
    min_relevance_score: float = float(os.getenv("RAG_MIN_RELEVANCE_SCORE", "0.58"))
    min_keyword_score: float = float(os.getenv("RAG_MIN_KEYWORD_SCORE", "0.05"))


@dataclass(frozen=True)
class WebSearchConfig:
    tavily_api_key: str = os.getenv("TAVILY_API_KEY", "")
    max_results: int = int(os.getenv("TAVILY_MAX_RESULTS", "3"))
    enabled: bool = os.getenv("ENABLE_TAVILY_SEARCH", "true").lower() == "true"


@dataclass(frozen=True)
class AppConfig:
    title: str = os.getenv("APP_TITLE", "保险产品知识助手")
    max_history_messages: int = int(os.getenv("MAX_HISTORY_MESSAGES", "10"))


MODEL_CONFIG = ModelConfig()
RAG_CONFIG = RagConfig()
WEB_SEARCH_CONFIG = WebSearchConfig()
APP_CONFIG = AppConfig()
