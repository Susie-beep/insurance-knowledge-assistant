import json
import urllib.request

from config import WebSearchConfig


class TavilySearch:
    def __init__(self, config: WebSearchConfig):
        self.config = config

    @property
    def available(self) -> bool:
        return self.config.enabled and bool(self.config.tavily_api_key)

    def search(self, query: str) -> list[dict]:
        if not self.available:
            return []

        payload = {
            "api_key": self.config.tavily_api_key,
            "query": query,
            "max_results": self.config.max_results,
            "search_depth": "basic",
            "include_answer": False,
        }
        request = urllib.request.Request(
            "https://api.tavily.com/search",
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=20) as response:
            data = json.loads(response.read().decode("utf-8"))
        return [
            {
                "title": item.get("title", ""),
                "url": item.get("url", ""),
                "content": item.get("content", ""),
            }
            for item in data.get("results", [])
        ]
