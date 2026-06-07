"""
琪亚娜AI模型自动测试脚本
自动运行所有测试场景并输出结果
"""
import asyncio
import json
import aiohttp


class KianaAutoTest:
    def __init__(self):
        self.api_key = "sk-06473a288c4a459d8c78fd5e904ce867"
        self.base_url = "https://dashscope.aliyuncs.com/compatible-mode/v1"
        
        with open("characters/kiana.json", "r", encoding="utf-8") as f:
            char_data = json.load(f)
        self.system_prompt = char_data.get("system_prompt", "")
        
        self.test_scenarios = [
            {"name": "日常问候", "input": "琪亚娜，你好呀！今天过得怎么样？"},
            {"name": "关于芽衣", "input": "琪亚娜，你和芽衣是什么关系呀？"},
            {"name": "关于姬子老师", "input": "能跟我说说姬子老师吗？"},
            {"name": "吃货属性", "input": "你最喜欢吃什么？"},
            {"name": "傲娇反应", "input": "琪亚娜你真是个可爱的女孩子呢！"},
            {"name": "认真话题", "input": "你觉得守护世界这件事有意义吗？"},
            {"name": "经典台词", "input": "为世界上所有的美好而战！"},
            {"name": "布洛妮娅", "input": "布洛妮娅是个什么样的人？"},
            {"name": "身份认同", "input": "你觉得自己是K-423还是真正的琪亚娜？"},
            {"name": "安慰人", "input": "我今天心情不太好..."}
        ]
        
        self.param_configs = {
            "组合A_自然活泼": {
                "temperature": 0.95,
                "top_p": 0.9,
                "max_tokens": 2500,
                "presence_penalty": 0.2,
                "frequency_penalty": 0.3
            },
            "组合B_稳定不出错": {
                "temperature": 0.85,
                "top_p": 0.8,
                "max_tokens": 2500,
                "presence_penalty": 0.1,
                "frequency_penalty": 0.1
            },
            "组合C_更有创意": {
                "temperature": 1.0,
                "top_p": 0.95,
                "max_tokens": 2500,
                "presence_penalty": 0.4,
                "frequency_penalty": 0.4
            },
            "当前配置": {
                "temperature": 0.95,
                "top_p": 0.85,
                "max_tokens": 2500,
                "presence_penalty": 0.3,
                "frequency_penalty": 0.3
            }
        }

    async def test_single(self, user_input, config_name, config):
        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": user_input}
        ]
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": "qwen-max",
            "messages": messages,
            "stream": False,
            **config
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload
            ) as response:
                if response.status == 200:
                    result = await response.json()
                    return result["choices"][0]["message"]["content"]
                else:
                    return f"[错误] {await response.text()}"

    async def run_test(self, config_name=None):
        configs = {config_name: self.param_configs[config_name]} if config_name else self.param_configs
        
        all_results = {}
        
        for c_name, c_config in configs.items():
            print(f"\n\n{'#'*80}")
            print(f"# 参数组合：{c_name}")
            print(f"# Temperature: {c_config['temperature']}, Top_p: {c_config['top_p']}")
            print(f"# Presence_penalty: {c_config['presence_penalty']}, Frequency_penalty: {c_config['frequency_penalty']}")
            print(f"{'#'*80}\n")
            
            results = []
            for i, scenario in enumerate(self.test_scenarios, 1):
                print(f"[{i}/{len(self.test_scenarios)}] 测试：{scenario['name']}")
                print(f"  输入：{scenario['input']}")
                
                reply = await self.test_single(scenario["input"], c_name, c_config)
                
                print(f"  回复：{reply[:100]}{'...' if len(reply) > 100 else ''}")
                print()
                
                results.append({
                    "scenario": scenario["name"],
                    "input": scenario["input"],
                    "reply": reply
                })
            
            all_results[c_name] = results
            
            with open(f"test_results_{c_name}.json", "w", encoding="utf-8") as f:
                json.dump(results, f, ensure_ascii=False, indent=2)
            
            print(f"✓ {c_name} 完成，结果已保存")
        
        return all_results


async def main():
    tester = KianaAutoTest()
    
    print("="*80)
    print("琪亚娜AI模型自动测试")
    print("="*80)
    print("\n正在测试当前配置...\n")
    
    await tester.run_test("当前配置")
    
    print("\n" + "="*80)
    print("测试完成！")
    print("="*80)


if __name__ == "__main__":
    asyncio.run(main())
