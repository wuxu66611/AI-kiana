import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

class Config:
    DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY", "")
    MODEL_NAME = os.getenv("MODEL_NAME", "qwen-max")
    SERVER_HOST = os.getenv("SERVER_HOST", "127.0.0.1")
    SERVER_PORT = int(os.getenv("SERVER_PORT", "8000"))
    
    BASE_DIR = Path(__file__).resolve().parent.parent
    DATA_DIR = BASE_DIR / "data"
    CHARACTERS_DIR = BASE_DIR / "characters"
    HISTORY_DIR = DATA_DIR / "history"
    TRAINING_DIR = DATA_DIR / "training"
    
    for d in [DATA_DIR, CHARACTERS_DIR, HISTORY_DIR, TRAINING_DIR]:
        d.mkdir(parents=True, exist_ok=True)
