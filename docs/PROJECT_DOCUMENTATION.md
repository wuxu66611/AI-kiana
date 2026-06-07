# 琪亚娜 AI 桌面聊天助手 - 项目技术文档

**版本**: 1.0.0  
**最后更新**: 2026-05-19  
**作者**: Kiana Team  

---

## 目录

1. [项目概述](#1-项目概述)
2. [系统架构](#2-系统架构)
3. [技术栈](#3-技术栈)
4. [项目结构](#4-项目结构)
5. [核心模块详解](#5-核心模块详解)
6. [角色配置系统](#6-角色配置系统)
7. [API 接口文档](#7-api-接口文档)
8. [桌面应用](#8-桌面应用)
9. [模型微调](#9-模型微调)
10. [部署与运行](#10-部署与运行)
11. [环境配置](#11-环境配置)
12. [开发指南](#12-开发指南)
13. [常见问题](#13-常见问题)

---

## 1. 项目概述

### 1.1 项目简介

琪亚娜 AI 桌面聊天助手是一个基于 FastAPI + Electron 的角色扮演 AI 聊天应用。项目以《崩坏3》中的角色琪亚娜·卡斯兰娜为默认角色，提供沉浸式的角色对话体验，并支持多角色扩展。

### 1.2 核心特性

- **角色系统**：基于 JSON 配置的角色定义，支持多角色管理和自定义角色创建
- **自然对话**：使用通义千问大模型（qwen-max）驱动，结合精细化 prompt 工程实现拟人化对话
- **对话历史**：完整的会话管理，支持多会话切换和历史记录导出
- **语音合成**：集成 TTS 服务，支持文字转语音功能
- **桌面悬浮窗**：Electron 实现的半透明桌面聊天框，始终置顶，可拖动
- **系统托盘**：后台常驻运行，通过托盘菜单快速访问
- **快捷键**：支持全局快捷键（Ctrl+Shift+K）显示/隐藏聊天框
- **LoRA 微调**：支持使用自定义对话数据对本地模型进行 LoRA 微调

### 1.3 设计理念

项目采用 **前后端分离** 架构：
- **后端**：FastAPI 提供 RESTful API 和 WebSocket 流式输出
- **前端**：原生 HTML/CSS/JS，可作为 Web 应用独立运行
- **桌面端**：Electron 将 Web 前端封装为桌面应用，并管理后端进程

---

## 2. 系统架构

### 2.1 整体架构图

```
┌─────────────────────────────────────────────────────────────┐
│                    Electron 桌面应用                         │
│  ┌───────────────────────────────────────────────────────┐  │
│  │                   主进程 (main.js)                     │  │
│  │  ┌─────────────┐  ┌──────────────┐  ┌──────────────┐  │  │
│  │  │  窗口管理    │  │  后端进程管理 │  │  系统托盘     │  │  │
│  │  │  (悬浮窗)    │  │  (spawn)     │  │  (Tray/Menu) │  │  │
│  │  └─────────────┘  └──────────────┘  └──────────────┘  │  │
│  └───────────────────────────────────────────────────────┘  │
│  ┌───────────────────────────────────────────────────────┐  │
│  │               渲染进程 (Web 前端)                       │  │
│  │  ┌─────────────┐  ┌──────────────┐  ┌──────────────┐  │  │
│  │  │  聊天界面    │  │  语音输入     │  │  消息渲染     │  │  │
│  │  │  floating   │  │  Speech API  │  │  流式输出     │  │  │
│  │  └─────────────┘  └──────────────┘  └──────────────┘  │  │
│  └───────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                              │
                              │ HTTP / SSE
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                     FastAPI 后端服务                         │
│  ┌─────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │  main.py     │  │  LLMService  │  │  TTSService  │       │
│  │  (路由层)    │  │  (AI 对话)   │  │  (语音合成)   │       │
│  └─────────────┘  └──────────────┘  └──────────────┘       │
│  ┌─────────────┐  ┌──────────────┐                         │
│  │CharacterMgr │  │ HistoryMgr   │                         │
│  │ (角色管理)   │  │ (历史管理)    │                         │
│  └─────────────┘  └──────────────┘                         │
└─────────────────────────────────────────────────────────────┘
                              │
                    ┌─────────┼─────────┐
                    ▼         ▼         ▼
              ┌────────┐ ┌────────┐ ┌────────┐
              │ DashScope│ │ JSON   │ │ JSON   │
              │  API    │ │ 角色文件│ │ 历史文件│
              └────────┘ └────────┘ └────────┘
```

### 2.2 数据流向

```
用户输入 → 前端 JS → POST /api/chat/{character_id}/{session_id}
                ↓
        FastAPI 路由层
                ↓
        HistoryManager.add_message() → 保存用户消息到 JSON
                ↓
        HistoryManager.get_history() → 获取最近 N 条历史
                ↓
        build_system_prompt() → 构建角色 system prompt
                ↓
        LLMService.chat() → 调用 DashScope API（流式）
                ↓
        StreamingResponse → SSE 流式返回给前端
                ↓
        前端逐段渲染 → 显示回复
                ↓
        HistoryManager.add_message() → 保存 AI 回复到 JSON
```

---

## 3. 技术栈

### 3.1 后端技术

| 技术 | 版本 | 用途 |
|------|------|------|
| Python | 3.10+ | 后端运行环境 |
| FastAPI | 0.115.0 | Web 框架，提供 RESTful API |
| Uvicorn | 0.32.0 | ASGI 服务器 |
| aiohttp | 3.13.5 | 异步 HTTP 客户端，用于调用外部 API |
| pydantic | 2.10.0 | 数据验证和配置管理 |
| python-dotenv | 1.0.1 | 环境变量加载 |
| jinja2 | 3.1.4 | 模板引擎 |
| aiofiles | 24.1.0 | 异步文件操作 |

### 3.2 前端技术

| 技术 | 用途 |
|------|------|
| HTML5 | 页面结构 |
| CSS3 | 样式和动画 |
| JavaScript (ES6+) | 交互逻辑 |
| Web Speech API | 语音识别输入 |

### 3.3 桌面应用

| 技术 | 版本 | 用途 |
|------|------|------|
| Electron | ^28.0.0 | 桌面应用框架 |
| electron-builder | ^24.9.1 | 打包和发布 |
| electron-packager | ^17.1.2 | 跨平台打包 |

### 3.4 AI 服务

| 服务 | 模型/引擎 | 用途 |
|------|-----------|------|
| LLM | 通义千问 qwen-max | 对话生成 |
| TTS | sambert-zhichu-v1 / longxiaochun | 文字转语音 |
| 微调模型 | Qwen2-0.5B + LoRA | 本地角色模型（可选） |

---

## 4. 项目结构

```
Kiana/
├── main.py                      # FastAPI 后端主入口
├── .env                         # 环境变量配置（API Key 等）
├── requirements.txt             # Python 依赖列表
│
├── config/
│   └── settings.py              # 配置管理模块
│
├── services/
│   ├── llm.py                   # LLM 服务：调用 DashScope API
│   └── tts.py                   # TTS 服务：文字转语音
│
├── managers/
│   ├── character.py             # 角色管理：增删改查角色配置
│   └── history.py               # 历史管理：会话存储与导出
│
├── characters/
│   └── kiana.json               # 琪亚娜角色配置文件
│
├── data/
│   ├── history/
│   │   └── kiana/               # 对话历史文件（JSON）
│   │       └── {session_id}.json
│   ├── training/                # 微调训练数据
│   │   └── kiana_training.jsonl
│   └── audio/                   # TTS 生成的音频文件
│
├── static/                      # Web 前端静态资源
│   ├── index.html               # 主页面（完整聊天界面）
│   ├── floating-chat.html       # 悬浮聊天框页面
│   ├── css/
│   │   ├── style.css            # 主页面样式
│   │   └── floating-chat.css    # 悬浮框样式
│   └── js/
│       ├── app.js               # 主页面逻辑
│       └── floating-chat.js     # 悬浮框逻辑
│
├── desktop/                     # Electron 桌面应用
│   ├── main.js                  # 主进程：窗口、托盘、后端管理
│   ├── preload.js               # 预加载脚本：安全桥接
│   ├── package.json             # Electron 配置
│   ├── assets/
│   │   └── tray-icon.ico        # 托盘图标
│   └── dist/                    # 打包输出目录
│
├── scripts/
│   ├── finetune_kiana.py        # LoRA 微调脚本
│   ├── test_kiana_model.py      # 本地模型测试脚本
│   └── monitor_training.py      # 训练监控脚本
│
├── models/
│   └── kiana-qwen2-0.5b-lora/   # 微调后的 LoRA 权重
│
├── docs/
│   ├── PROJECT_DOCUMENTATION.md # 项目技术文档（本文档）
│   └── finetune_guide.md        # 微调指南
│
├── install.bat                  # 一键安装脚本（Windows）
├── 开发模式启动.bat              # 开发模式启动脚本
└── 启动桌面应用.bat              # 生产模式启动脚本
```

---

## 5. 核心模块详解

### 5.1 后端主入口 (main.py)

**文件路径**: `g:\123\AIChat\Kiana\main.py`

#### 核心功能

1. **FastAPI 应用初始化**
   ```python
   app = FastAPI(title="Kiana AI Chatbot")
   ```

2. **CORS 中间件**：允许跨域请求
3. **静态文件挂载**：`/static` 和 `/audio` 路径

#### 核心路由

| 路由 | 方法 | 功能 |
|------|------|------|
| `/` | GET | 返回主页面 |
| `/floating` | GET | 返回悬浮聊天框页面 |
| `/api/characters` | GET | 获取角色列表 |
| `/api/characters/{id}` | GET | 获取单个角色详情 |
| `/api/characters` | POST | 创建新角色 |
| `/api/characters/{id}` | PUT | 更新角色信息 |
| `/api/characters/{id}` | DELETE | 删除角色 |
| `/api/characters/{id}/clone` | POST | 克隆角色 |
| `/api/chat/{character_id}/{session_id}` | POST | 流式聊天（SSE） |
| `/api/chat/{character_id}/{session_id}/complete` | POST | 完整响应聊天 |
| `/api/chat` | POST | 简化聊天接口 |
| `/api/history/{character_id}/{session_id}` | GET | 获取对话历史 |
| `/api/history/{character_id}/{session_id}` | DELETE | 清空对话历史 |
| `/api/history/{character_id}/sessions` | GET | 获取会话列表 |
| `/api/session/create` | GET | 创建新会话 |
| `/api/tts` | POST | 文字转语音 |
| `/api/config` | GET | 获取后端配置 |

#### System Prompt 构建

`build_system_prompt()` 函数从角色 JSON 配置中组装完整的 system prompt，包括：
- 角色基本信息（system_prompt）
- 核心准则（core_guidelines）
- 性格核心（personality_core）
- 性格转变（personality_shift）
- 情绪概率系统（emotional_probability）
- 情绪动态（emotional_dynamics）
- 说话规则（speech_rules）
- 说话风格（speech_style）
- 重要关系（relationships）
- 关键记忆（key_memories_to_reference_naturally）
- 重要规则（important_rules）
- 对话示例（example_dialogues）

### 5.2 LLM 服务 (services/llm.py)

**文件路径**: `g:\123\AIChat\Kiana\services\llm.py`

#### 功能

封装与 DashScope API 的通信，支持流式和非流式两种模式。

#### 模型参数配置

```python
model_params = {
    "qwen-max": {"temperature": 1.0, "top_p": 0.9, "max_tokens": 2500, 
                 "presence_penalty": 0.4, "frequency_penalty": 0.3},
    "qwen-plus": {"temperature": 0.9, "top_p": 0.9, "max_tokens": 2000},
    "qwen-turbo": {"temperature": 0.8, "top_p": 0.9, "max_tokens": 1500}
}
```

#### 关键参数说明

| 参数 | 作用 |
|------|------|
| temperature | 控制回复随机性，值越高回复越有创意 |
| top_p | 核采样参数，控制词汇选择的多样性 |
| max_tokens | 最大生成 token 数量 |
| presence_penalty | 存在惩罚，降低重复话题的可能性 |
| frequency_penalty | 频率惩罚，降低重复用词的可能性 |
| enable_thinking | 关闭深度思考模式，提高响应速度 |

#### 流式输出

使用 SSE (Server-Sent Events) 实现流式输出，前端可以逐字显示回复内容：

```python
async def chat(self, messages, system_prompt, stream=False) -> AsyncGenerator[str, None]:
    if stream:
        async for chunk in self._stream_response(headers, payload):
            yield chunk
```

### 5.3 TTS 服务 (services/tts.py)

**文件路径**: `g:\123\AIChat\Kiana\services\tts.py`

#### 功能

调用 DashScope TTS API 将文本转换为语音。

#### 配置

```python
tts_model = "sambert-zhichu-v1"
voice = "longxiaochun"  # 语音音色
format = "mp3"
sample_rate = 48000
```

### 5.4 角色管理 (managers/character.py)

**文件路径**: `g:\123\AIChat\Kiana\managers\character.py`

#### 功能

提供角色的 CRUD 操作：

| 方法 | 功能 |
|------|------|
| `list_characters()` | 列出所有角色 |
| `get_character(id)` | 获取角色详情 |
| `create_character(data)` | 创建新角色 |
| `update_character(id, data)` | 更新角色信息 |
| `clone_character(id, name)` | 克隆角色 |
| `delete_character(id)` | 删除角色 |

#### 存储方式

每个角色对应一个 JSON 文件，存储在 `characters/` 目录下，文件名即为角色 ID。

### 5.5 历史管理 (managers/history.py)

**文件路径**: `g:\123\AIChat\Kiana\managers\history.py`

#### 功能

管理对话历史和训练数据导出：

| 方法 | 功能 |
|------|------|
| `get_history(character_id, session_id)` | 获取会话历史 |
| `add_message(character_id, session_id, role, content)` | 添加消息 |
| `clear_history(character_id, session_id)` | 清空会话 |
| `get_session_list(character_id)` | 获取会话列表 |
| `export_training_data(character_id, path)` | 导出训练数据 |

#### 存储结构

```
data/history/{character_id}/{session_id}.json
```

每个会话文件存储为一个消息数组：
```json
[
  {
    "role": "user",
    "content": "你好",
    "timestamp": "2026-05-19T08:00:00"
  },
  {
    "role": "assistant", 
    "content": "你好呀！有什么想聊的？",
    "timestamp": "2026-05-19T08:00:01"
  }
]
```

#### 训练数据导出格式

导出为 JSONL 格式，每行一个训练样本：
```jsonl
{"input": "用户输入", "output": "AI回复", "session": "session_id", "timestamp": "..."}
```

---

## 6. 角色配置系统

### 6.1 角色配置文件结构

角色配置文件位于 `characters/{character_id}.json`，以琪亚娜为例：

```json
{
  "name": "琪亚娜·卡斯兰娜",
  "display_name": "Kiana",
  "version": "7.0-PostFinality-Humble",
  "description": "角色描述",
  "system_prompt": "角色基本设定",
  "core_guidelines": ["核心准则数组"],
  "personality_core": "性格核心描述",
  "personality_shift": "性格转变描述",
  "emotional_probability": {
    "基础情绪分布": "...",
    "日常闲聊": "..."
  },
  "emotional_progression_on_repeat": "重复提问情绪递进描述",
  "speech_style": {
    "常用口头禅": ["哼", "喂喂", "本小姐"],
    "思考时的语气": ["唔...", "嗯..."],
    "情绪词": ["嘿嘿", "哈哈"],
    "不要用的开头": ["嗨！", "你好！"],
    "推荐开头方式": ["直接说事情", "用语气词开头"],
    "句尾语气词": "呢、嘛、哦、呀、诶、吧"
  },
  "speech_rules": ["说话规则数组"],
  "key_memories_to_reference_naturally": ["关键记忆数组"],
  "relationships": {
    "芽衣": "关系描述",
    "姬子老师": "关系描述"
  },
  "important_rules": ["重要规则数组"],
  "example_dialogues": ["对话示例数组"]
}
```

### 6.2 配置字段详解

| 字段 | 类型 | 用途 |
|------|------|------|
| name | string | 角色全名 |
| display_name | string | 显示名称 |
| version | string | 角色配置版本 |
| description | string | 角色简介 |
| system_prompt | string | 系统提示词开头 |
| core_guidelines | array | 核心行为准则 |
| personality_core | string | 性格核心描述 |
| personality_shift | string | 性格演变描述 |
| emotional_probability | object | 情绪概率分布 |
| emotional_progression_on_repeat | string | 重复提问情绪递进 |
| speech_style | object | 说话风格详细配置 |
| speech_rules | array | 说话规则 |
| key_memories_to_reference_naturally | array | 关键记忆 |
| relationships | object | 角色关系 |
| important_rules | array | 重要规则 |
| example_dialogues | array | 对话示例 |

### 6.3 说话风格配置

`speech_style` 是控制角色说话方式的核心配置：

```json
"speech_style": {
  "常用口头禅": ["哼", "喂喂", "本小姐", "笨蛋", "嘛"],
  "思考时的语气": ["唔...", "嗯...", "这个嘛..."],
  "情绪词": ["嘿嘿", "哈哈", "欸嘿"],
  "不要用的开头": ["嗨！", "你好！", "嗯..."],
  "推荐开头方式": ["直接说事情", "用语气词开头", "说一半留一半"],
  "句尾语气词": "呢、嘛、哦、呀、诶、吧",
  "省略号用法": "思考时自然使用，不要每一句都用",
  "感叹号用法": "兴奋和热血时用，日常聊天少用",
  "口头禅频率": "不要每句话都带语气词，适度即可"
}
```

---

## 7. API 接口文档

### 7.1 聊天接口（流式）

**POST** `/api/chat/{character_id}/{session_id}`

#### 请求体
```json
{
  "message": "你好，琪亚娜"
}
```

#### 响应
Server-Sent Events 流式输出

#### 示例
```
你好呀！有什么想聊的吗？
```

### 7.2 聊天接口（完整响应）

**POST** `/api/chat/{character_id}/{session_id}/complete`

#### 请求体
```json
{
  "message": "你好，琪亚娜"
}
```

#### 响应
```json
{
  "success": true,
  "data": {
    "message": "你好呀！有什么想聊的吗？"
  }
}
```

### 7.3 简化聊天接口

**POST** `/api/chat`

#### 请求体
```json
{
  "message": "你好",
  "session_id": "abc123"
}
```

#### 响应
```json
{
  "success": true,
  "reply": "你好呀！"
}
```

### 7.4 角色管理接口

**GET** `/api/characters`

#### 响应
```json
{
  "success": true,
  "data": [
    {
      "id": "kiana",
      "name": "琪亚娜·卡斯兰娜",
      "display_name": "Kiana",
      "description": "...",
      "created_at": "..."
    }
  ]
}
```

### 7.5 历史管理接口

**GET** `/api/history/{character_id}/{session_id}`

#### 响应
```json
{
  "success": true,
  "data": [
    {"role": "user", "content": "你好", "timestamp": "..."},
    {"role": "assistant", "content": "你好呀！", "timestamp": "..."}
  ]
}
```

### 7.6 TTS 接口

**POST** `/api/tts`

#### 请求体
```json
{
  "text": "你好呀！"
}
```

#### 响应
```json
{
  "success": true,
  "data": {
    "audio": "base64_encoded_audio_data",
    "format": "mp3"
  }
}
```

---

## 8. 桌面应用

### 8.1 Electron 架构

```
┌─────────────────────────────────────────┐
│               主进程                     │
│  ┌──────────────┐  ┌─────────────────┐  │
│  │  窗口管理     │  │  后端进程管理    │  │
│  │  createWindow│  │  spawn python   │  │
│  └──────────────┘  └─────────────────┘  │
│  ┌──────────────┐  ┌─────────────────┐  │
│  │  系统托盘     │  │  IPC 通信       │  │
│  │  Tray/Menu   │  │  ipcMain/on    │  │
│  └──────────────┘  └─────────────────┘  │
└─────────────────────────────────────────┘
              │ IPC (contextBridge)
              ▼
┌─────────────────────────────────────────┐
│             渲染进程                     │
│  ┌──────────────┐  ┌─────────────────┐  │
│  │  聊天界面     │  │  语音输入       │  │
│  │  HTML/CSS    │  │  Speech API    │  │
│  └──────────────┘  └─────────────────┘  │
└─────────────────────────────────────────┘
```

### 8.2 主进程 (desktop/main.js)

#### 核心功能

1. **后端进程管理**
   - `startBackend()`: 启动 FastAPI 后端
   - `stopBackend()`: 停止后端进程
   - `restartBackend()`: 重启后端
   - 进程生命周期管理和状态追踪

2. **窗口管理**
   - 创建透明悬浮窗口（400x600，置顶，可拖动）
   - 窗口位置记忆
   - 最小化到托盘

3. **系统托盘**
   - 托盘图标
   - 上下文菜单：打开聊天框、重启后端、退出
   - 双击托盘图标显示/隐藏窗口

4. **全局快捷键**
   - Ctrl+Shift+K：显示/隐藏聊天框

5. **日志系统**
   - 结构化日志（类型、消息、时间戳）
   - 日志缓冲区（最多 500 条）
   - 实时推送到渲染进程

6. **系统资源监控**
   - CPU 使用率
   - 内存使用率

#### 窗口创建配置

```javascript
mainWindow = new BrowserWindow({
    x: x,                      // 屏幕右下角
    y: y,
    width: 400,
    height: 600,
    frame: false,              // 无边框
    transparent: true,         // 透明背景
    resizable: false,          // 不可调整大小
    movable: true,             // 可拖动
    alwaysOnTop: true,         // 始终置顶
    skipTaskbar: false,        // 显示在任务栏
    show: true,                // 立即显示
    webPreferences: {
        preload: path.join(__dirname, 'preload.js'),
        nodeIntegration: false,
        contextIsolation: true,
        webSecurity: false
    }
})
```

#### 进程管理

```javascript
// 进程生成号机制，防止旧进程事件干扰
let backendGeneration = 0

function startBackend() {
    const currentGeneration = ++backendGeneration
    backendProcess = spawn(pythonPath, [backendPath], {
        cwd: backendDir,
        env: {
            ...process.env,
            PYTHONIOENCODING: 'utf-8',
            PYTHONUNBUFFERED: '1'
        }
    })
    
    // 只在当前生成号的事件才会被处理
    backendProcess.stdout.on('data', (data) => {
        if (backendGeneration !== currentGeneration) return
        // ...
    })
}
```

### 8.3 预加载脚本 (desktop/preload.js)

使用 `contextBridge` 安全地暴露 API 给渲染进程：

```javascript
contextBridge.exposeInMainWorld('electronAPI', {
    minimizeWindow: () => ipcRenderer.send('minimize-window'),
    closeWindow: () => ipcRenderer.send('close-window'),
    getWindowPosition: () => ipcRenderer.sendSync('get-window-position'),
    onWindowMoved: (callback) => ipcRenderer.on('window-moved', callback)
})
```

### 8.4 IPC 通信

#### 渲染进程 → 主进程

| 通道 | 类型 | 功能 |
|------|------|------|
| `minimize-window` | send | 最小化窗口 |
| `close-window` | send | 关闭窗口（隐藏） |
| `get-window-position` | sendSync | 获取窗口位置 |

#### 主进程 → 渲染进程

| 通道 | 类型 | 功能 |
|------|------|------|
| `backend-log` | event | 后端日志推送 |
| `backend-status-changed` | event | 后端状态变化 |
| `window-moved` | event | 窗口位置变化 |

---

## 9. 模型微调

### 9.1 概述

项目支持使用 LoRA（Low-Rank Adaptation）对 Qwen2 系列模型进行微调，使模型学习特定角色的对话风格。

### 9.2 微调脚本 (scripts/finetune_kiana.py)

#### 功能

- 加载 JSONL 格式的训练数据
- 使用 HuggingFace Transformers 和 PEFT 库
- 配置 LoRA 参数并执行训练
- 保存 LoRA 权重

#### 使用方式

```bash
# 默认配置
python scripts/finetune_kiana.py

# 自定义 epoch 数量
python scripts/finetune_kiana.py --epochs 3

# 使用不同模型
python scripts/finetune_kiana.py --model_name Qwen/Qwen2-1.5B-Instruct

# 查看配置但不训练
python scripts/finetune_kiana.py --dry_run
```

#### LoRA 配置

```python
lora_config = LoraConfig(
    r=16,                                    # LoRA rank
    lora_alpha=32,                           # LoRA alpha
    target_modules=[
        "q_proj", "k_proj", "v_proj", "o_proj",
        "gate_proj", "up_proj", "down_proj"
    ],
    lora_dropout=0.05,
    bias="none",
    task_type="CAUSAL_LM"
)
```

#### 训练参数

```python
training_args = TrainingArguments(
    output_dir=output_dir,
    num_train_epochs=1,
    per_device_train_batch_size=1,
    gradient_accumulation_steps=2,
    learning_rate=2e-4,
    warmup_ratio=0.03,
    fp16=False,
    bf16=False,
    use_cpu=True,           # 当前配置为 CPU 训练
    logging_steps=10,
    save_steps=50,
    save_total_limit=3,
    remove_unused_columns=False,
    report_to="none"
)
```

### 9.3 训练数据格式

训练数据位于 `data/training/kiana_training_chatml.jsonl`，使用 ChatML 格式：

```jsonl
{"messages": [{"role": "user", "content": "你好"}, {"role": "assistant", "content": "你好呀！"}]}
{"messages": [{"role": "user", "content": "今天天气怎么样"}, {"role": "assistant", "content": "我也不太清楚呢..."}]}
```

### 9.4 训练数据导出

使用历史管理器的 `export_training_data()` 方法，可以从对话历史自动生成训练数据：

```python
history_manager.export_training_data("kiana", "data/training")
```

### 9.5 当前限制

- **设备**: 当前配置为 CPU 训练（RTX 5050 架构暂不被 PyTorch 稳定版支持）
- **模型**: Qwen/Qwen2-0.5B（约 1GB 内存）
- **训练速度**: CPU 训练较慢，建议使用 GPU 环境

---

## 10. 部署与运行

### 10.1 环境要求

- **Python**: 3.10+
- **Node.js**: 18+（仅桌面应用）
- **npm**: 9+（仅桌面应用）
- **操作系统**: Windows 10/11

### 10.2 安装步骤

#### 1. 安装 Python 依赖

```bash
pip install -r requirements.txt
```

#### 2. 配置环境变量

创建 `.env` 文件：

```env
DASHSCOPE_API_KEY=your_api_key_here
MODEL_NAME=qwen-max
SERVER_HOST=0.0.0.0
SERVER_PORT=8000
```

#### 3. 启动后端服务

```bash
python main.py
```

#### 4. 安装桌面应用依赖

```bash
cd desktop
npm install
```

#### 5. 启动桌面应用

```bash
# 开发模式
npm start

# 或使用批处理文件
.\开发模式启动.bat
```

### 10.3 启动方式

| 方式 | 命令 | 说明 |
|------|------|------|
| 仅后端 | `python main.py` | 仅启动后端服务，可通过浏览器访问 |
| 开发模式 | `.\开发模式启动.bat` | Electron 开发模式，便于调试 |
| 生产模式 | `.\启动桌面应用.bat` | 启动打包后的应用 |

### 10.4 打包桌面应用

```bash
cd desktop

# 使用 electron-builder 打包
npm run build

# 打包为 NSIS 安装程序
npm run build:nsis

# 打包为便携版
npm run build:portable

# 使用 electron-packager 打包
npm run package
```

打包输出位于 `desktop/dist/` 目录。

### 10.5 访问地址

- **主页面**: http://localhost:8000
- **悬浮聊天框**: http://localhost:8000/floating

---

## 11. 环境配置

### 11.1 环境变量 (.env)

| 变量 | 默认值 | 说明 |
|------|--------|------|
| DASHSCOPE_API_KEY | (空) | 通义千问 API Key |
| MODEL_NAME | qwen-max | 使用的模型名称 |
| SERVER_HOST | 127.0.0.1 | 服务监听地址 |
| SERVER_PORT | 8000 | 服务端口 |

### 11.2 Python 依赖 (requirements.txt)

```
fastapi==0.115.0
uvicorn==0.32.0
openai==1.55.0
pydantic==2.10.0
python-dotenv==1.0.1
aiofiles==24.1.0
jinja2==3.1.4
aiohttp==3.13.5
```

### 11.3 Node.js 依赖 (desktop/package.json)

```json
{
  "devDependencies": {
    "electron": "^28.0.0",
    "electron-builder": "^24.9.1",
    "electron-packager": "^17.1.2"
  }
}
```

---

## 12. 开发指南

### 12.1 添加新角色

1. 在 `characters/` 目录下创建新的 JSON 文件，例如 `characters/aria.json`
2. 参考 `kiana.json` 的结构填写角色配置
3. 重启后端服务即可使用

### 12.2 修改角色行为

编辑角色 JSON 文件中的以下字段：
- `system_prompt`: 修改角色基本设定
- `core_guidelines`: 调整行为准则
- `speech_style`: 修改说话风格
- `important_rules`: 添加或修改规则
- `example_dialogues`: 更新对话示例

### 12.3 添加新功能

#### 添加 API 路由

在 `main.py` 中添加新的路由：

```python
@app.post("/api/new-feature")
async def new_feature(data: dict = Body()):
    # 实现逻辑
    return {"success": True, "data": result}
```

#### 添加新服务

在 `services/` 目录下创建新模块：

```python
# services/new_service.py
class NewService:
    async def do_something(self):
        pass

new_service = NewService()
```

在 `main.py` 中导入并使用：

```python
from services.new_service import new_service
```

### 12.4 调试技巧

#### 查看后端日志

```bash
# 运行后端服务时添加 verbose 模式
python main.py --log-level debug
```

#### 查看 Electron 日志

开发模式下，Electron 控制台会输出详细日志，包括：
- 后端启动状态
- 页面加载状态
- IPC 通信日志

#### 使用浏览器调试

直接访问 http://localhost:8000/floating，使用浏览器开发者工具调试前端。

### 12.5 代码规范

- Python 代码遵循 PEP 8 规范
- JavaScript 代码使用 ES6+ 语法
- 注释使用中文
- 变量命名：Python 使用 snake_case，JS 使用 camelCase

---

## 13. 常见问题

### 13.1 后端服务启动失败

**问题**: `ModuleNotFoundError: No module named 'fastapi'`

**解决**: 
```bash
pip install -r requirements.txt
```

### 13.2 Electron 窗口不显示

**问题**: 程序在后台运行但聊天框不显示

**解决**:
1. 确保后端服务已启动（端口 8000）
2. 检查 `main.js` 中 `show: true` 配置
3. 查看控制台日志，确认页面加载状态

### 13.3 API 请求失败

**问题**: `[错误] API请求失败: 401`

**解决**: 检查 `.env` 文件中的 `DASHSCOPE_API_KEY` 是否正确

### 13.4 模型回复重复

**问题**: 模型回复一直重复相同内容

**解决**: 
1. 在角色配置中调整 `presence_penalty` 和 `frequency_penalty`
2. 添加规则到 `important_rules`：`不要重复使用相同的句式`

### 13.5 语音输入不工作

**问题**: 点击麦克风按钮无反应

**解决**:
1. 确保浏览器支持 Web Speech API（推荐 Chrome）
2. 授予浏览器麦克风权限
3. 在 Electron 中需要额外配置麦克风权限

### 13.6 打包后找不到资源

**问题**: 打包后的应用报错找不到 `main.py`

**解决**: 确保 `package.json` 中的 `extraResources` 配置正确包含了所需文件

---

## 附录

### A. 版本历史

| 版本 | 日期 | 变更 |
|------|------|------|
| 1.0.0 | 2026-05-19 | 初始版本，完整功能实现 |

### B. 相关资源

- [FastAPI 官方文档](https://fastapi.tiangolo.com/)
- [Electron 官方文档](https://www.electronjs.org/)
- [通义千问 API 文档](https://help.aliyun.com/zh/dashscope/)
- [HuggingFace Transformers](https://huggingface.co/docs/transformers/)
- [PEFT 文档](https://huggingface.co/docs/peft/)

### C. 许可证

MIT License

---

*文档生成时间: 2026-05-19*  
*项目路径: g:\123\AIChat\Kiana*
