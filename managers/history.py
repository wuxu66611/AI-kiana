import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional
from config.settings import Config


class HistoryManager:
    def __init__(self):
        self.history_dir = Config.HISTORY_DIR
        self.history_dir.mkdir(parents=True, exist_ok=True)

    def get_conversation_path(self, character_id: str, session_id: str) -> Path:
        char_dir = self.history_dir / character_id
        char_dir.mkdir(exist_ok=True)
        return char_dir / f"{session_id}.json"

    def get_history(self, character_id: str, session_id: str) -> list:
        file_path = self.get_conversation_path(character_id, session_id)
        if not file_path.exists():
            return []
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def add_message(self, character_id: str, session_id: str, role: str, content: str) -> dict:
        messages = self.get_history(character_id, session_id)
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat()
        }
        messages.append(message)
        file_path = self.get_conversation_path(character_id, session_id)
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(messages, f, ensure_ascii=False, indent=2)
        return message

    def clear_history(self, character_id: str, session_id: str) -> bool:
        file_path = self.get_conversation_path(character_id, session_id)
        if file_path.exists():
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump([], f)
            return True
        return False

    def get_session_list(self, character_id: str) -> list:
        char_dir = self.history_dir / character_id
        if not char_dir.exists():
            return []
        sessions = []
        for file in char_dir.glob("*.json"):
            with open(file, "r", encoding="utf-8") as f:
                messages = json.load(f)
            if messages:
                sessions.append({
                    "session_id": file.stem,
                    "message_count": len(messages),
                    "last_message": messages[-1]["content"][:50],
                    "last_time": messages[-1]["timestamp"]
                })
        return sessions

    def export_training_data(self, character_id: str, export_path: Optional[str] = None) -> list:
        char_dir = self.history_dir / character_id
        if not char_dir.exists():
            return []
        training_data = []
        for file in char_dir.glob("*.json"):
            with open(file, "r", encoding="utf-8") as f:
                messages = json.load(f)
            for i, msg in enumerate(messages):
                if msg["role"] == "user" and i + 1 < len(messages) and messages[i + 1]["role"] == "assistant":
                    training_data.append({
                        "input": msg["content"],
                        "output": messages[i + 1]["content"],
                        "session": file.stem,
                        "timestamp": msg["timestamp"]
                    })
        if export_path:
            export_file = Path(export_path) / f"{character_id}_training.jsonl"
            with open(export_file, "w", encoding="utf-8") as f:
                for item in training_data:
                    f.write(json.dumps(item, ensure_ascii=False) + "\n")
        return training_data


history_manager = HistoryManager()
