"""
优化后快速验证测试
"""
import asyncio
import json
import aiohttp

api_key = "sk-06473a288c4a459d8c78fd5e904ce867"
base_url = "https://dashscope.aliyuncs.com/compatible-mode/v1"

with open("characters/kiana.json", "r", encoding="utf-8") as f:
    char_data = json.load(f)
system_prompt = char_data.get("system_prompt", "")

config = {
    "temperature": 1.0,
    "top_p": 0.9,
    "max_tokens": 2500,
    "presence_penalty": 0.4,
    "frequency_penalty": 0.3
}

test_cases = [
    "琪亚娜，你好呀！今天过得怎么样？",
    "你最喜欢吃什么？",
    "琪亚娜你真是个可爱的女孩子呢！",
    "我今天心情不太好..."
]

async def test():
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    print("=" * 70)
    print("优化后快速验证测试")
    print("=" * 70)
    
    for i, user_input in enumerate(test_cases, 1):
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_input}
        ]
        payload = {
            "model": "qwen-max",
            "messages": messages,
            "stream": False,
            **config
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(f"{base_url}/chat/completions", headers=headers, json=payload) as resp:
                result = await resp.json()
                reply = result["choices"][0]["message"]["content"]
                
        print(f"\n[{i}/{len(test_cases)}] 输入：{user_input}")
        print(f"回复：{reply}")
        print("-" * 70)

asyncio.run(test())
