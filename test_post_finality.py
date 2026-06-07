"""
终焉之后琪亚娜快速验证测试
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
    ("日常问候", "琪亚娜，你好呀！最近怎么样？"),
    ("关于芽衣", "琪亚娜，你现在还会想念芽衣吗？"),
    ("关于姬子老师", "姬子老师的事情，你现在还会难过吗？"),
    ("月球生活", "在月球上一个人待着，会孤独吗？"),
    ("被夸奖", "琪亚娜，你真的很了不起呢！"),
    ("安慰人", "我今天心情不太好..."),
    ("终焉之后", "跨越终焉之后，你有什么感受？"),
    ("经典台词", "为世界上所有的美好而战！"),
]

async def test():
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    print("=" * 80)
    print("终焉之后琪亚娜快速验证测试")
    print("=" * 80)
    
    for name, user_input in test_cases:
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
        
        print(f"\n{'─'*80}")
        print(f"【{name}】")
        print(f"输入：{user_input}")
        print(f"\n琪亚娜：{reply}")
    
    print(f"\n{'='*80}")
    print("测试完成！")
    print("=" * 80)

asyncio.run(test())
