import logging

from llm_client import QwenChatClient
from config import MODEL_CONFIG, RAG_CONFIG, WEB_SEARCH_CONFIG
from local_retriever import LocalHybridRetriever
from web_search import TavilySearch


logger = logging.getLogger(__name__)


SYSTEM_PROMPT = """你是一个专业、谨慎的保险知识库问答助手。
回答规则：
1. 只能依据“本地知识库”中的资料回答。
2. 禁止使用你自己的通用知识、训练知识或常识补充知识库之外的内容。
3. 如果本地知识库没有明确相关资料，必须回答“当前知识库中没有找到相关资料，无法基于现有资料回答。”
4. 不要编造条款、责任范围、免责事项、保险金额或产品定义。
5. 回答要使用中文，结构清晰，并列出来源文件。"""


class RagService:
    def __init__(self):
        self.retriever = LocalHybridRetriever(MODEL_CONFIG, RAG_CONFIG)
        self.llm = QwenChatClient(MODEL_CONFIG)
        self.web_search = TavilySearch(WEB_SEARCH_CONFIG)

    def stream_answer(self, query: str, history: list[dict]):
        result = self.answer_with_trace(query, history)
        yield result["answer"]

    def answer_with_trace(self, query: str, history: list[dict]) -> dict:
        local_results = self.retriever.search(query)
        sufficient = self._has_sufficient_local_context(local_results)
        trace = {
            "query": query,
            "mode": "local_knowledge_only",
            "local_sufficient": sufficient,
            "thresholds": {
                "min_relevance_score": RAG_CONFIG.min_relevance_score,
                "min_keyword_score": RAG_CONFIG.min_keyword_score,
            },
            "retrieved": self._trace_local_results(local_results),
            "web_search_enabled": False,
            "web_results": [],
        }

        if not sufficient:
            answer = "当前知识库中没有找到相关资料，无法基于现有资料回答。"
            return {"answer": answer, "trace": trace}

        messages = self._build_messages(query, history, local_results, [])
        answer = "".join(self.llm.stream_chat(messages))
        return {"answer": answer, "trace": trace}

    def _has_sufficient_local_context(self, local_results: list[dict]) -> bool:
        if not local_results:
            return False
        best = local_results[0]
        if best.get("score", 0) >= RAG_CONFIG.min_relevance_score:
            return True
        return best.get("keyword_score", 0) >= RAG_CONFIG.min_keyword_score

    def _should_use_web_search(self, query: str, local_results: list[dict]) -> bool:
        if not self.web_search.available:
            return False
        if not local_results:
            return True
        web_keywords = ("最近", "最新", "新闻", "推荐", "现在", "市场", "互联网")
        return any(keyword in query for keyword in web_keywords)

    def _trace_local_results(self, results: list[dict]) -> list[dict]:
        traced = []
        for item in results:
            traced.append(
                {
                    "source": item.get("source", ""),
                    "chunk_index": item.get("chunk_index", 0),
                    "score": round(item.get("score", 0), 4),
                    "semantic_score": round(item.get("semantic_score", 0), 4),
                    "keyword_score": round(item.get("keyword_score", 0), 4),
                    "preview": item.get("content", "")[:220],
                }
            )
        return traced

    def _build_messages(
        self,
        query: str,
        history: list[dict],
        local_results: list[dict],
        web_results: list[dict],
    ) -> list[dict]:
        knowledge = self._format_local_knowledge(local_results)
        web_context = self._format_web_results(web_results)
        context = f"{knowledge}\n\n{web_context}".strip()

        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        if context:
            messages.append(
                {
                    "role": "system",
                    "content": f"以下是本轮可用参考资料：\n\n{context}",
                }
            )
        messages.extend(history)
        messages.append({"role": "user", "content": query})
        return messages

    def _format_local_knowledge(self, results: list[dict]) -> str:
        if not results:
            return "本地知识库：未检索到高相关片段。"

        blocks = ["本地知识库："]
        for index, item in enumerate(results, start=1):
            blocks.append(
                "\n".join(
                    [
                        f"[{index}] 来源文件：{item['source']}，片段：{item['chunk_index']}，得分：{item['score']:.2f}",
                        f"语义分：{item.get('semantic_score', 0):.2f}，关键词分：{item.get('keyword_score', 0):.2f}",
                        item["content"],
                    ]
                )
            )
        return "\n\n".join(blocks)

    def _format_web_results(self, results: list[dict]) -> str:
        if not results:
            return ""

        blocks = ["网络搜索结果："]
        for index, item in enumerate(results, start=1):
            blocks.append(
                "\n".join(
                    [
                        f"[{index}] {item.get('title', '')}",
                        f"URL：{item.get('url', '')}",
                        item.get("content", ""),
                    ]
                )
            )
        return "\n\n".join(blocks)
