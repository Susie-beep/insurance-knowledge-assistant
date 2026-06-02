import json
import logging
import sys
from http.server import BaseHTTPRequestHandler
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config import APP_CONFIG
from memory import SessionMemory
from rag_service import RagService


logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

rag_service = RagService()
session_memory = SessionMemory(max_messages=APP_CONFIG.max_history_messages)


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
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

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8")
        return json.loads(raw or "{}")

    def _send_json(self, data: dict, status: int = 200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
