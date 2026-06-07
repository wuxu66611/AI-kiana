import aiohttp
import asyncio

BASE_URL = "http://localhost:8000"

async def test_chat(message: str, session_id: str = None):
    """测试单次对话 - 读取流式响应"""
    async with aiohttp.ClientSession() as session:
        if not session_id:
            async with session.get(f"{BASE_URL}/api/session/create") as resp:
                result = await resp.json()
                session_id = result["session_id"]
        
        async with session.post(
            f"{BASE_URL}/api/chat",
            json={"message": message, "session_id": session_id}
        ) as resp:
            # 读取流式响应
            chunks = []
            async for chunk in resp.content.iter_any():
                chunks.append(chunk.decode('utf-8'))
            return ''.join(chunks), session_id

async def main():
    print("=" * 60)
    print("  琪亚娜 AI 聊天测试 v7.0 - 谦逊版")
    print("=" * 60)
    
    # 创建会话
    async with aiohttp.ClientSession() as session:
        async with session.get(f"{BASE_URL}/api/session/create") as resp:
            result = await resp.json()
            session_id = result["session_id"]
    
    test_cases = [
        "琪亚娜，你今天心情怎么样？",
        "你可是拯救世界的英雄啊！",
        "你是救世主！",
        "你是救世主！你是救世主！",
        "你是救世主！你是救世主！你是救世主！",
        "你是救世主！你是救世主！你是救世主！你是救世主！",
        "你和芽衣现在关系怎么样？",
        "姬子老师的事情，你现在怎么看？",
        "在月球上一个人，会想念地球吗？",
        "琪亚娜你真是个笨蛋",
        "今天心情不太好...",
        "你觉得自己值得这一切吗？",
        "为世界上所有的美好而战！",
        "琪亚娜，最近怎么样？",
        "你喜欢吃什么？"
    ]
    
    for i, msg in enumerate(test_cases, 1):
        print(f"\n--- 测试 {i}/{len(test_cases)} ---")
        print(f"用户: {msg}")
        try:
            reply, session_id = await test_chat(msg, session_id)
            print(f"琪亚娜: {reply}")
        except Exception as e:
            print(f"错误: {e}")
        
        await asyncio.sleep(0.3)
    
    print("\n" + "=" * 60)
    print("  测试完成")
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(main())
