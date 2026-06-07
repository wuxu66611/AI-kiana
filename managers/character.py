import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional
from config.settings import Config


class CharacterManager:
    def __init__(self):
        self.characters_dir = Config.CHARACTERS_DIR
        self.characters_dir.mkdir(parents=True, exist_ok=True)

    def list_characters(self):
        characters = []
        for file in self.characters_dir.glob("*.json"):
            with open(file, "r", encoding="utf-8") as f:
                char = json.load(f)
                characters.append({
                    "id": file.stem,
                    "name": char.get("name", ""),
                    "display_name": char.get("display_name", ""),
                    "description": char.get("description", ""),
                    "avatar_url": char.get("avatar_url", ""),
                    "created_at": char.get("created_at", ""),
                    "updated_at": char.get("updated_at", "")
                })
        return characters

    def get_character(self, character_id: str) -> Optional[dict]:
        file_path = self.characters_dir / f"{character_id}.json"
        if not file_path.exists():
            return None
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def create_character(self, data: dict) -> str:
        char_id = data.get("id", str(uuid.uuid4())[:8])
        now = datetime.now().isoformat()
        character = {
            "name": data.get("name", ""),
            "display_name": data.get("display_name", ""),
            "description": data.get("description", ""),
            "system_prompt": data.get("system_prompt", ""),
            "tags": data.get("tags", []),
            "avatar_url": data.get("avatar_url", ""),
            "greeting_message": data.get("greeting_message", ""),
            "created_at": now,
            "updated_at": now
        }
        file_path = self.characters_dir / f"{char_id}.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(character, f, ensure_ascii=False, indent=2)
        return char_id

    def update_character(self, character_id: str, data: dict) -> bool:
        file_path = self.characters_dir / f"{character_id}.json"
        if not file_path.exists():
            return False
        with open(file_path, "r", encoding="utf-8") as f:
            character = json.load(f)
        for key, value in data.items():
            if key in character:
                character[key] = value
        character["updated_at"] = datetime.now().isoformat()
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(character, f, ensure_ascii=False, indent=2)
        return True

    def clone_character(self, source_id: str, new_name: str) -> str:
        source = self.get_character(source_id)
        if not source:
            return None
        new_id = f"{source_id}_clone_{str(uuid.uuid4())[:6]}"
        now = datetime.now().isoformat()
        clone = {
            **source,
            "id": new_id,
            "name": new_name,
            "display_name": new_name,
            "created_at": now,
            "updated_at": now
        }
        file_path = self.characters_dir / f"{new_id}.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(clone, f, ensure_ascii=False, indent=2)
        return new_id

    def delete_character(self, character_id: str) -> bool:
        file_path = self.characters_dir / f"{character_id}.json"
        if file_path.exists():
            file_path.unlink()
            return True
        return False


character_manager = CharacterManager()
