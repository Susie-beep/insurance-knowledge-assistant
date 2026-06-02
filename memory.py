import time


class SessionMemory:
    def __init__(self, max_messages: int = 10):
        self.max_messages = max_messages
        self.histories: dict[str, list[dict]] = {}

    def new_session_id(self) -> str:
        return str(time.time())

    def get(self, session_id: str) -> list[dict]:
        return self.histories.setdefault(session_id, [])

    def append_turn(self, session_id: str, user_query: str, assistant_answer: str) -> None:
        history = self.get(session_id)
        history.append({"role": "user", "content": user_query})
        history.append({"role": "assistant", "content": assistant_answer})
        self.histories[session_id] = history[-self.max_messages :]
