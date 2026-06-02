# 保险产品知识助手

这是一个可独立部署的面试 demo：面向保险集团销售、客服、渠道经理、产品支持等业务人员，提供可追溯的产品知识问答能力。

## 功能

- 读取 `docs/` 中的保险产品资料
- 对文档切块并生成本地 embedding 索引
- 使用语义检索 + BM25 关键词检索混合排序
- 严格基于本地知识库回答，知识库不足时拒答
- 展示命中文档、片段号、语义分、关键词分和最终分
- 提供复制答案、有用/无用反馈、生成客户话术、转工单/商机等原型入口
- 使用 Python 标准库提供 Web 前端，不依赖 Gradio

## 目录

```text
.
├── web_app.py              # 运行入口
├── rag_service.py          # RAG 编排
├── local_retriever.py      # 本地混合检索
├── llm_client.py           # DashScope API 调用
├── document_loader.py      # 文档读取
├── chunker.py              # 文本切块
├── memory.py               # 会话记忆
├── config.py               # 配置
├── web_search.py           # 预留 Tavily 搜索模块
├── docs/                   # 知识库文档
├── requirements.txt
└── .gitignore
```

## 运行

建议使用 Python 3.9+。

安装依赖：

```bash
pip install -r requirements.txt
```

配置环境变量：

```bash
export DASHSCOPE_API_KEY="你的 DashScope API Key"
```

Windows PowerShell：

```powershell
$env:DASHSCOPE_API_KEY="你的 DashScope API Key"
```

启动：

```bash
python web_app.py
```

打开：

```text
http://127.0.0.1:7860/
```

仓库中包含预生成的 `local_index.json`，用于 Vercel Serverless 环境快速冷启动。更新 `docs/` 后，建议在本地删除并重新生成该文件，再提交。

## Vercel 部署

Vercel 不运行 `python web_app.py` 这种常驻 HTTP 服务。本仓库已经适配为：

- `index.html`：静态前端
- `api/chat.py`：Vercel Python Serverless Function

在 Vercel 导入 GitHub 仓库后，配置环境变量：

```text
DASHSCOPE_API_KEY=你的 DashScope API Key
```

其他构建设置保持默认即可。

## 可配置项

| 环境变量 | 默认值 | 说明 |
|---|---|---|
| `DASHSCOPE_API_KEY` | 无 | 必填 |
| `DASHSCOPE_BASE_URL` | `https://dashscope.aliyuncs.com/compatible-mode/v1` | DashScope OpenAI-compatible 地址 |
| `QWEN_CHAT_MODEL` | `qwen-max` | 回答模型 |
| `QWEN_EMBEDDING_MODEL` | `text-embedding-v4` | 向量模型 |
| `QWEN_EMBEDDING_DIMENSIONS` | `1024` | 向量维度 |
| `DOCS_DIR` | `./docs` | 文档目录 |
| `LOCAL_INDEX_PATH` | `./local_index.json` | 本地索引缓存 |
| `RAG_CHUNK_SIZE` | `500` | 切块长度 |
| `RAG_CHUNK_OVERLAP` | `80` | 切块重叠 |
| `RAG_SEARCH_SIZE` | `5` | 返回片段数量 |
| `RAG_MIN_RELEVANCE_SCORE` | `0.58` | 本地知识库足够性的最终分阈值 |
| `RAG_MIN_KEYWORD_SCORE` | `0.05` | 关键词兜底阈值 |

## 记忆策略

当前 demo 的对话历史保存在本地运行进程中。企业落地时建议长期保存问答记录、反馈、引用来源、用户角色和业务对象 ID，用于合规审计、知识库优化、质检和个性化推荐。
