from collections.abc import Iterable
import json
import urllib.request

from config import ModelConfig


class QwenChatClient:
    def __init__(self, config: ModelConfig):
        if not config.api_key:
            raise ValueError("DASHSCOPE_API_KEY is required.")
        self.config = config

    def stream_chat(self, messages: list[dict]) -> Iterable[str]:
        payload = {
            "model": self.config.chat_model,
            "messages": messages,
            "temperature": self.config.temperature,
            "top_p": self.config.top_p,
            "stream": True,
        }
        request = build_json_request(
            f"{self.config.base_url.rstrip('/')}/chat/completions",
            self.config.api_key,
            payload,
        )
        with urllib.request.urlopen(request, timeout=120) as response:
            for raw_line in response:
                line = raw_line.decode("utf-8", errors="ignore").strip()
                if not line.startswith("data: "):
                    continue
                data = line[len("data: ") :]
                if data == "[DONE]":
                    break
                try:
                    event = json.loads(data)
                    delta = event["choices"][0].get("delta", {}).get("content", "")
                    if delta:
                        yield delta
                except Exception:
                    continue


class QwenEmbeddingClient:
    def __init__(self, config: ModelConfig):
        if not config.api_key:
            raise ValueError("DASHSCOPE_API_KEY is required.")
        self.config = config

    def embed_query(self, text: str) -> list[float]:
        return self.embed_texts([text])[0]

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        embeddings = []
        for text in texts:
            payload = {
                "model": self.config.embedding_model,
                "input": text,
                "dimensions": self.config.embedding_dimensions,
                "encoding_format": "float",
            }
            request = build_json_request(
                f"{self.config.base_url.rstrip('/')}/embeddings",
                self.config.api_key,
                payload,
            )
            with urllib.request.urlopen(request, timeout=120) as response:
                data = json.loads(response.read().decode("utf-8"))
            embeddings.append(data["data"][0]["embedding"])
        return embeddings


def build_json_request(url: str, api_key: str, payload: dict) -> urllib.request.Request:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    return urllib.request.Request(
        url,
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
