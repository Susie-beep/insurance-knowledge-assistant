import json
import logging
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from config import APP_CONFIG
from memory import SessionMemory
from rag_service import RagService


HOST = "127.0.0.1"
PORT = 7860

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

rag_service = RagService()
session_memory = SessionMemory(max_messages=APP_CONFIG.max_history_messages)


HTML = """<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>保险产品知识助手</title>
  <style>
    * { box-sizing: border-box; }
    body { margin: 0; font-family: Arial, "Microsoft YaHei", sans-serif; background: #f6f7f9; color: #1f2937; }
    .layout { min-height: 100vh; display: grid; grid-template-columns: 282px 1fr; }
    aside { background: #fff; border-right: 1px solid #e5e7eb; padding: 22px 18px; }
    .brand { display: flex; align-items: center; gap: 10px; font-size: 20px; font-weight: 700; margin-bottom: 18px; }
    .dot { width: 34px; height: 34px; border-radius: 8px; background: #0f766e; display: inline-block; }
    .side-copy { color: #6b7280; font-size: 13px; line-height: 1.55; margin-bottom: 20px; }
    .section-label { color: #6b7280; font-size: 12px; margin: 18px 0 8px; }
    .nav button { width: 100%; text-align: left; padding: 11px 12px; border: 0; background: transparent; border-radius: 8px; font-size: 14px; color: #374151; cursor: pointer; }
    .nav button.active, .nav button:hover { background: #ecfdf5; color: #0f766e; }
    .platforms { color: #4b5563; font-size: 13px; line-height: 1.6; padding-left: 18px; margin: 0; }
    .platforms li { margin-bottom: 7px; }
    .platforms b { color: #1f2937; }
    .side-note { color: #4b5563; font-size: 13px; line-height: 1.6; border-top: 1px solid #e5e7eb; margin-top: 18px; padding-top: 12px; }
    .side-note b { color: #1f2937; }
    main { display: flex; flex-direction: column; height: 100vh; }
    header { padding: 16px 9vw 12px; border-bottom: 1px solid #e5e7eb; background: #fff; }
    h1 { margin: 0; font-size: 24px; font-weight: 700; color: #0f766e; }
    .sub { margin-top: 6px; color: #4b5563; font-size: 13px; line-height: 1.45; max-width: 960px; }
    .chips { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 9px; }
    .chip { border: 1px solid #d1fae5; background: #ecfdf5; color: #047857; border-radius: 16px; padding: 5px 10px; font-size: 12px; }
    #chat { flex: 1; overflow-y: auto; padding: 18px 9vw 24px; }
    .msg { max-width: 920px; margin: 0 auto 14px; display: flex; }
    .msg.user { justify-content: flex-end; }
    .bubble { padding: 13px 15px; border-radius: 8px; line-height: 1.65; white-space: pre-wrap; word-break: break-word; box-shadow: 0 1px 2px rgba(0,0,0,.04); }
    .user .bubble { background: #d1fae5; color: #065f46; }
    .assistant .bubble { background: #fff; color: #374151; border: 1px solid #eef0f3; }
    .actions { max-width: 920px; margin: -6px auto 12px; display: flex; gap: 8px; flex-wrap: wrap; }
    .actions button { border: 1px solid #d1d5db; background: #fff; color: #374151; border-radius: 6px; padding: 6px 9px; cursor: pointer; font-size: 12px; }
    .actions button:hover { background: #f9fafb; }
    .trace { max-width: 920px; margin: 0 auto 18px; background: #fff; border: 1px solid #e5e7eb; border-radius: 8px; overflow: hidden; }
    .trace summary { cursor: pointer; padding: 10px 12px; color: #374151; font-size: 14px; background: #f9fafb; }
    .trace-body { padding: 12px; font-size: 13px; line-height: 1.55; color: #4b5563; }
    .trace-meta { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 6px 14px; margin-bottom: 10px; }
    .hit { border-top: 1px solid #eef0f3; padding-top: 10px; margin-top: 10px; }
    .hit-title { font-weight: 700; color: #1f2937; margin-bottom: 4px; }
    .hit-preview { white-space: pre-wrap; word-break: break-word; color: #6b7280; }
    .suggestions { display: flex; gap: 10px; justify-content: center; flex-wrap: wrap; padding: 0 24px 16px; }
    .suggestions button { border: 1px solid #e5e7eb; background: #fff; border-radius: 18px; padding: 8px 14px; cursor: pointer; color: #374151; }
    .composer { padding: 16px 9vw 24px; background: #f7f8fa; }
    .input-wrap { max-width: 920px; margin: 0 auto; display: flex; gap: 10px; background: #fff; border: 1px solid #d1d5db; border-radius: 24px; padding: 8px 8px 8px 18px; }
    textarea { flex: 1; border: 0; outline: 0; resize: none; min-height: 40px; max-height: 120px; font-size: 15px; line-height: 1.5; font-family: inherit; }
    #send { width: 44px; height: 40px; border: 0; border-radius: 20px; background: #0f766e; color: #fff; cursor: pointer; font-size: 16px; }
    #send:disabled { opacity: .6; cursor: wait; }
    @media (max-width: 760px) {
      .layout { grid-template-columns: 1fr; }
      aside { display: none; }
      h1 { font-size: 25px; }
      header, #chat, .composer { padding-left: 16px; padding-right: 16px; }
    }
  </style>
</head>
<body>
  <div class="layout">
    <aside>
      <div class="brand"><span class="dot"></span><span>保险产品知识助手</span></div>
      <div class="side-copy">面向销售、客服、渠道经理和产品支持的一线知识问答能力，可嵌入多个业务系统。</div>
      <div class="nav">
        <button class="active">产品问答</button>
        <button onclick="toast('产品资料库')">产品资料库</button>
        <button onclick="toast('话术模板')">话术模板</button>
      </div>
      <div class="section-label">建议嵌入入口</div>
      <ul class="platforms">
        <li><b>CRM 客户页：</b>结合客户行业和商机阶段推荐产品解释。</li>
        <li><b>销售作业台：</b>报价、方案、拜访前快速查保障范围。</li>
        <li><b>客服工单页：</b>基于条款来源生成可追溯答复。</li>
        <li><b>产品知识库：</b>作为资料检索、培训和产品支持入口。</li>
      </ul>
      <div class="section-label">记忆策略</div>
      <div class="side-note">
        <b>当前：</b>对话历史保存在本地运行进程中。<br>
        <b>企业落地：</b>建议长期保存问答记录、反馈、引用来源、用户角色和业务对象 ID，用于合规审计、知识库优化、质检和个性化推荐。
      </div>
    </aside>
    <main>
      <header>
        <h1>面向保险业务人员的可追溯产品知识助手</h1>
        <div class="sub">用于大型保险集团的 CRM、客服工作台、销售作业台和产品知识库。系统只基于本地产品资料回答，展示命中文档和相关性分数，帮助一线人员快速确认保障范围、适用场景、产品差异和客户解释话术。</div>
        <div class="chips">
          <span class="chip">本地知识库限定回答</span>
          <span class="chip">来源可追溯</span>
          <span class="chip">支持销售/客服场景</span>
          <span class="chip">可嵌入 CRM 与工单系统</span>
        </div>
      </header>
      <section id="chat"></section>
      <div class="suggestions" id="suggestions">
        <button>介绍一下雇主责任险</button>
        <button>雇主责任险和工伤保险有什么主要区别？</button>
        <button>施工保主要适用于哪些场景？</button>
        <button>帮我生成给企业客户的解释话术</button>
      </div>
      <div class="composer">
        <div class="input-wrap">
          <textarea id="query" placeholder="输入产品、条款、场景或客户问题..."></textarea>
          <button id="send">-&gt;</button>
        </div>
      </div>
    </main>
  </div>
  <script>
    const sessionId = String(Date.now()) + Math.random().toString(16).slice(2);
    const chat = document.querySelector("#chat");
    const query = document.querySelector("#query");
    const send = document.querySelector("#send");
    const suggestions = document.querySelector("#suggestions");

    function toast(name) { alert(name + "：原型入口，企业落地时可对接对应业务模块。"); }
    function addMessage(role, text) {
      const row = document.createElement("div");
      row.className = "msg " + role;
      const bubble = document.createElement("div");
      bubble.className = "bubble";
      bubble.textContent = text;
      row.appendChild(bubble);
      chat.appendChild(row);
      chat.scrollTop = chat.scrollHeight;
      return bubble;
    }
    function addActions(answerText) {
      const row = document.createElement("div");
      row.className = "actions";
      const actions = [
        ["复制答案", async () => {
          await navigator.clipboard.writeText(answerText);
          alert("答案已复制");
        }],
        ["有用", () => alert("已记录正向反馈。企业版可回写质检和知识库优化数据。")],
        ["无用", () => alert("已记录负向反馈。企业版可收集原因并进入知识运营待办。")],
        ["生成客户话术", () => alert("原型功能：可基于答案生成面向客户的合规话术。")],
        ["转工单/商机", () => alert("原型功能：可带着问题、答案和引用来源回写 CRM 或客服工单。")]
      ];
      actions.forEach(([label, handler]) => {
        const button = document.createElement("button");
        button.textContent = label;
        button.addEventListener("click", handler);
        row.appendChild(button);
      });
      chat.appendChild(row);
    }
    function addTrace(trace) {
      const details = document.createElement("details");
      details.className = "trace";
      details.open = true;
      const summary = document.createElement("summary");
      summary.textContent = "运行过程与引用依据";
      const body = document.createElement("div");
      body.className = "trace-body";

      const meta = document.createElement("div");
      meta.className = "trace-meta";
      const rows = [
        ["检索模式", trace.mode || ""],
        ["知识库是否足够", trace.local_sufficient ? "是" : "否"],
        ["相关性阈值", String(trace.thresholds?.min_relevance_score ?? "")],
        ["关键词阈值", String(trace.thresholds?.min_keyword_score ?? "")],
        ["网络搜索", trace.web_search_enabled ? "启用" : "未启用"]
      ];
      rows.forEach(([k, v]) => {
        const item = document.createElement("div");
        item.textContent = k + "：" + v;
        meta.appendChild(item);
      });
      body.appendChild(meta);

      const hits = trace.retrieved || [];
      if (!hits.length) {
        const empty = document.createElement("div");
        empty.textContent = "没有检索到本地知识片段。";
        body.appendChild(empty);
      } else {
        hits.forEach((hit, index) => {
          const block = document.createElement("div");
          block.className = "hit";
          const title = document.createElement("div");
          title.className = "hit-title";
          title.textContent = `${index + 1}. ${hit.source} / 片段 ${hit.chunk_index}`;
          const score = document.createElement("div");
          score.textContent = `最终分 ${hit.score}，语义分 ${hit.semantic_score}，关键词分 ${hit.keyword_score}`;
          const preview = document.createElement("div");
          preview.className = "hit-preview";
          preview.textContent = hit.preview || "";
          block.appendChild(title);
          block.appendChild(score);
          block.appendChild(preview);
          body.appendChild(block);
        });
      }

      details.appendChild(summary);
      details.appendChild(body);
      chat.appendChild(details);
      chat.scrollTop = chat.scrollHeight;
    }
    async function ask(text) {
      text = text.trim();
      if (!text || send.disabled) return;
      suggestions.style.display = "none";
      addMessage("user", text);
      const bubble = addMessage("assistant", "正在检索本地知识库并生成回答...");
      query.value = "";
      send.disabled = true;
      try {
        const response = await fetch("/api/chat", {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({session_id: sessionId, query: text})
        });
        const data = await response.json();
        bubble.textContent = data.answer || data.error || "没有返回内容。";
        if (data.answer) addActions(data.answer);
        if (data.trace) addTrace(data.trace);
      } catch (error) {
        bubble.textContent = "请求失败：" + error;
      } finally {
        send.disabled = false;
        chat.scrollTop = chat.scrollHeight;
      }
    }
    send.addEventListener("click", () => ask(query.value));
    query.addEventListener("keydown", event => {
      if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        ask(query.value);
      }
    });
    suggestions.querySelectorAll("button").forEach(button => {
      button.addEventListener("click", () => ask(button.textContent));
    });
  </script>
</body>
</html>"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlparse(self.path).path
        if path in {"/", "/index.html"}:
            self._send_text(HTML, "text/html; charset=utf-8")
            return
        self.send_error(404)

    def do_POST(self):
        path = urlparse(self.path).path
        if path != "/api/chat":
            self.send_error(404)
            return

        try:
            payload = self._read_json()
            session_id = payload.get("session_id") or session_memory.new_session_id()
            query = payload.get("query", "").strip()
            if not query:
                self._send_json({"error": "问题不能为空。"}, status=400)
                return

            history = session_memory.get(session_id)
            result = rag_service.answer_with_trace(query, history)
            session_memory.append_turn(session_id, query, result["answer"])
            self._send_json(result)
        except Exception as exc:
            logging.exception("Request failed")
            self._send_json({"error": str(exc)}, status=500)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8")
        return json.loads(raw or "{}")

    def _send_json(self, data: dict, status: int = 200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_text(self, text: str, content_type: str, status: int = 200):
        body = text.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        logging.info("%s - %s", self.client_address[0], format % args)


def main():
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"Serving on http://{HOST}:{PORT}/")
    server.serve_forever()


if __name__ == "__main__":
    main()
