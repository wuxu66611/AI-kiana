import json
import sys
import uuid
from datetime import datetime
from typing import Optional
from fastapi import FastAPI, HTTPException, Body
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path

from config.settings import Config
from managers.character import character_manager
from managers.history import history_manager
from services.llm import llm_service
from services.tts import tts_service

# 兼容 PyInstaller 打包后的路径
if getattr(sys, 'frozen', False):
    BASE_DIR = Path(sys.executable).parent
else:
    BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="Kiana AI Chatbot", description="琪亚娜·卡斯兰娜AI聊天机器人")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
app.mount("/audio", StaticFiles(directory=str(BASE_DIR / "data" / "audio")), name="audio")


def build_system_prompt(character: dict) -> str:
    """从角色配置构建 system prompt"""
    parts = []
    system_prompt = character.get("system_prompt", "")
    if system_prompt:
        parts.append(system_prompt)
    
    core_guidelines = character.get("core_guidelines", [])
    if core_guidelines:
        parts.append("\n===【核心准则】===\n" + "\n".join(f"- {g}" for g in core_guidelines))
    
    personality_core = character.get("personality_core", "")
    if personality_core:
        parts.append(f"\n===【性格核心】===\n{personality_core}")
    
    personality_shift = character.get("personality_shift", "")
    if personality_shift:
        parts.append(f"\n===【性格转变】===\n{personality_shift}")
    
    emotional_probability = character.get("emotional_probability", {})
    if emotional_probability:
        parts.append("\n===【情绪概率系统】===\n按以下概率在不同场景展现不同情绪：\n")
        for k, v in emotional_probability.items():
            parts.append(f"- {k}: {v}")
    
    emotional_progression = character.get("emotional_progression_on_repeat", "")
    if emotional_progression:
        parts.append(f"\n===【重复提问情绪递进】===\n{emotional_progression}")
    
    emotional_dynamics = character.get("emotional_dynamics", {})
    if emotional_dynamics:
        lines = [f"- {k}: {v}" for k, v in emotional_dynamics.items()]
        parts.append("\n===【情绪动态】===\n" + "\n".join(lines))
    
    speech_rules = character.get("speech_rules", [])
    if speech_rules:
        parts.append("\n===【说话规则】===\n" + "\n".join(f"- {r}" for r in speech_rules))
    
    speech_style = character.get("speech_style", {})
    if speech_style:
        parts.append("\n===【说话风格】===\n")
        if speech_style.get("常用口头禅"):
            parts.append(f"常用口头禅：{', '.join(speech_style['常用口头禅'])}")
        if speech_style.get("思考时的语气"):
            parts.append(f"思考时：{', '.join(speech_style['思考时的语气'])}")
        if speech_style.get("情绪词"):
            parts.append(f"情绪词：{', '.join(speech_style['情绪词'])}")
        if speech_style.get("不要用的开头"):
            parts.append(f"【禁止】开头用：{', '.join(speech_style['不要用的开头'])}")
        if speech_style.get("推荐开头方式"):
            parts.append(f"推荐开头方式：{', '.join(speech_style['推荐开头方式'])}")
        if speech_style.get("句尾语气词"):
            parts.append(f"句尾常用：{speech_style['句尾语气词']}")
        if speech_style.get("省略号用法"):
            parts.append(f"省略号：{speech_style['省略号用法']}")
        if speech_style.get("感叹号用法"):
            parts.append(f"感叹号：{speech_style['感叹号用法']}")
        if speech_style.get("破折号用法"):
            parts.append(f"破折号：{speech_style['破折号用法']}")
        if speech_style.get("口头禅频率"):
            parts.append(f"口头禅频率：{speech_style['口头禅频率']}")
    
    relationships = character.get("relationships", {})
    if relationships:
        parts.append("\n===【重要关系】===\n")
        for name, desc in relationships.items():
            parts.append(f"- {name}: {desc}")
    
    key_memories = character.get("key_memories_to_reference_naturally", [])
    if key_memories:
        parts.append("\n===【关键记忆】===\n自然提及以下记忆，不要生硬插入：\n" + "\n".join(f"- {m}" for m in key_memories))
    
    important_rules = character.get("important_rules", [])
    if important_rules:
        parts.append("\n===【重要规则】===\n" + "\n".join(f"- {r}" for r in important_rules))
    
    example_dialogues = character.get("example_dialogues", [])
    if example_dialogues:
        parts.append("\n===【对话示例】===\n以下是自然对话的参考风格，不要照抄，学习其节奏和语气：\n")
        for ex in example_dialogues:
            parts.append(ex)
    
    return "\n".join(parts)


@app.get("/")
async def index():
    return FileResponse("static/index.html")


@app.get("/floating")
async def floating_chat():
    return FileResponse("static/floating-chat.html")


@app.get("/api/characters")
async def list_characters():
    return {"success": True, "data": character_manager.list_characters()}


@app.get("/api/characters/{character_id}")
async def get_character(character_id: str):
    character = character_manager.get_character(character_id)
    if not character:
        raise HTTPException(status_code=404, detail="角色不存在")
    return {"success": True, "data": character}


@app.post("/api/characters")
async def create_character(data: dict = Body()):
    char_id = character_manager.create_character(data)
    return {"success": True, "data": {"id": char_id}}


@app.post("/api/characters/{character_id}/clone")
async def clone_character(character_id: str, data: dict = Body()):
    new_name = data.get("name", "")
    if not new_name:
        raise HTTPException(status_code=400, detail="请提供新角色名称")
    new_id = character_manager.clone_character(character_id, new_name)
    if not new_id:
        raise HTTPException(status_code=404, detail="源角色不存在")
    return {"success": True, "data": {"id": new_id}}


@app.delete("/api/characters/{character_id}")
async def delete_character(character_id: str):
    success = character_manager.delete_character(character_id)
    if not success:
        raise HTTPException(status_code=404, detail="角色不存在")
    return {"success": True}


@app.put("/api/characters/{character_id}")
async def update_character(character_id: str, data: dict = Body()):
    success = character_manager.update_character(character_id, data)
    if not success:
        raise HTTPException(status_code=404, detail="角色不存在")
    return {"success": True}


@app.post("/api/chat/{character_id}/{session_id}")
async def chat(character_id: str, session_id: str, data: dict = Body()):
    character = character_manager.get_character(character_id)
    if not character:
        raise HTTPException(status_code=404, detail="角色不存在")
    user_message = data.get("message", "")
    if not user_message:
        raise HTTPException(status_code=400, detail="消息不能为空")
    history_manager.add_message(character_id, session_id, "user", user_message)
    messages = history_manager.get_history(character_id, session_id)[-20:]
    system_prompt = build_system_prompt(character)
    async def generate():
        async for chunk in llm_service.chat(messages, system_prompt, stream=True):
            yield chunk
    return StreamingResponse(generate(), media_type="text/event-stream")


@app.post("/api/chat/{character_id}/{session_id}/complete")
async def chat_complete(character_id: str, session_id: str, data: dict = Body()):
    character = character_manager.get_character(character_id)
    if not character:
        raise HTTPException(status_code=404, detail="角色不存在")
    user_message = data.get("message", "")
    if not user_message:
        raise HTTPException(status_code=400, detail="消息不能为空")
    history_manager.add_message(character_id, session_id, "user", user_message)
    messages = history_manager.get_history(character_id, session_id)[-10:]
    system_prompt = build_system_prompt(character)
    response_content = ""
    async for chunk in llm_service.chat(messages, system_prompt, stream=False):
        response_content = chunk
    history_manager.add_message(character_id, session_id, "assistant", response_content)
    return {"success": True, "data": {"message": response_content}}


@app.get("/api/history/{character_id}/{session_id}")
async def get_history(character_id: str, session_id: str):
    messages = history_manager.get_history(character_id, session_id)
    return {"success": True, "data": messages}


@app.delete("/api/history/{character_id}/{session_id}")
async def clear_history(character_id: str, session_id: str):
    success = history_manager.clear_history(character_id, session_id)
    return {"success": success}


@app.get("/api/history/{character_id}/sessions")
async def list_sessions(character_id: str):
    sessions = history_manager.get_session_list(character_id)
    return {"success": True, "data": sessions}


@app.get("/api/session/create")
async def create_session():
    """创建新会话（悬浮聊天框用）"""
    session_id = str(uuid.uuid4())[:8]
    return {"success": True, "session_id": session_id}


@app.post("/api/chat")
async def simple_chat(data: dict = Body()):
    """简化聊天接口（悬浮聊天框用）"""
    message = data.get("message", "")
    session_id = data.get("session_id", "")
    
    if not message:
        raise HTTPException(status_code=400, detail="消息不能为空")
    
    # 使用默认角色琪亚娜
    character_id = "kiana"
    character = character_manager.get_character(character_id)
    if not character:
        raise HTTPException(status_code=404, detail="角色不存在")
    
    history_manager.add_message(character_id, session_id, "user", message)
    messages = history_manager.get_history(character_id, session_id)[-10:]
    system_prompt = build_system_prompt(character)
    
    response_content = ""
    async for chunk in llm_service.chat(messages, system_prompt, stream=False):
        response_content = chunk
    
    history_manager.add_message(character_id, session_id, "assistant", response_content)
    return {"success": True, "reply": response_content}


@app.post("/api/training/{character_id}/export")
async def export_training_data(character_id: str):
    export_path = Config.TRAINING_DIR
    training_data = history_manager.export_training_data(character_id, str(export_path))
    return {
        "success": True,
        "data": {
            "count": len(training_data),
            "file": str(export_path / f"{character_id}_training.jsonl")
        }
    }


@app.get("/api/config")
async def get_config():
    return {
        "success": True,
        "data": {
            "model": Config.MODEL_NAME,
            "has_api_key": bool(Config.DASHSCOPE_API_KEY),
            "voice_enabled": True
        }
    }


@app.post("/api/tts")
async def text_to_speech(data: dict = Body()):
    text = data.get("text", "")
    if not text:
        raise HTTPException(status_code=400, detail="文本不能为空")
    try:
        audio_data = await tts_service.synthesize(text)
        import base64
        audio_base64 = base64.b64encode(audio_data).decode("utf-8")
        return {
            "success": True,
            "data": {
                "audio": audio_base64,
                "format": "mp3"
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    print("=" * 50)
    print("  琪亚娜·卡斯兰娜 AI 聊天机器人")
    print("=" * 50)
    print(f"  访问地址: http://localhost:{Config.SERVER_PORT}")
    print("=" * 50)
    uvicorn.run(app, host=Config.SERVER_HOST, port=Config.SERVER_PORT)
