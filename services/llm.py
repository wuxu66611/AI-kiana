import json
import logging
import aiohttp
from typing import AsyncGenerator, Optional, List, Dict
from config.settings import Config

logger = logging.getLogger(__name__)


class LLMService:
    def __init__(self):
        self.api_key = Config.DASHSCOPE_API_KEY
        self.model = Config.MODEL_NAME
        self.base_url = "https://dashscope.aliyuncs.com/compatible-mode/v1"
        self.model_params = {
            "qwen-max": {"temperature": 1.0, "top_p": 0.9, "max_tokens": 2500, "presence_penalty": 0.4, "frequency_penalty": 0.3},
            "qwen-plus": {"temperature": 0.9, "top_p": 0.9, "max_tokens": 2000},
            "qwen-turbo": {"temperature": 0.8, "top_p": 0.9, "max_tokens": 1500}
        }

    def get_model_params(self):
        return self.model_params.get(self.model, self.model_params["qwen-plus"])

    async def chat(self, messages: List[Dict[str, str]], system_prompt: Optional[str] = None, stream: bool = False) -> AsyncGenerator[str, None]:
        headers = {
            "Authorization": "Bearer {}".format(self.api_key),
            "Content-Type": "application/json"
        }
        params = self.get_model_params()
        if system_prompt:
            messages = [{"role": "system", "content": system_prompt}] + messages
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": stream,
            "temperature": params["temperature"],
            "top_p": params["top_p"],
            "max_tokens": params["max_tokens"],
            "enable_thinking": False,
            "presence_penalty": params.get("presence_penalty", 0),
            "frequency_penalty": params.get("frequency_penalty", 0)
        }
        # 日志埋点：记录模型生成回复时的参数
        logger.info(f"[LLM请求] model={self.model}, temperature={params['temperature']}, top_p={params['top_p']}, max_tokens={params['max_tokens']}, presence_penalty={params.get('presence_penalty', 0)}, frequency_penalty={params.get('frequency_penalty', 0)}")
        logger.info(f"[LLM请求] 消息数量={len(messages)}, 最后一条消息={messages[-1]['content'][:50]}...")
        if stream:
            async for chunk in self._stream_response(headers, payload):
                yield chunk
        else:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    "{}/chat/completions".format(self.base_url),
                    headers=headers,
                    json=payload
                ) as response:
                    if response.status == 200:
                        result = await response.json()
                        yield result["choices"][0]["message"]["content"]
                    else:
                        error_text = await response.text()
                        yield "[错误] API请求失败: {} - {}".format(response.status, error_text)

    async def _stream_response(self, headers: dict, payload: dict) -> AsyncGenerator[str, None]:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                "{}/chat/completions".format(self.base_url),
                headers=headers,
                json=payload
            ) as response:
                if response.status == 200:
                    async for line in response.content:
                        line = line.decode("utf-8").strip()
                        if line.startswith("data: "):
                            data = line[6:]
                            if data == "[DONE]":
                                break
                            try:
                                parsed = json.loads(data)
                                delta = parsed["choices"][0].get("delta", {})
                                content = delta.get("content", "")
                                if content:
                                    yield content
                            except json.JSONDecodeError:
                                continue
                else:
                    error_text = await response.text()
                    yield "[错误] API请求失败: {} - {}".format(response.status, error_text)


llm_service = LLMService()
