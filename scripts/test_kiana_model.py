"""
测试微调后的琪亚娜模型 - v3

优化 prompt 和生成策略，减少重复的 'assistant' 标识
"""

import os
import re
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel


def load_model(model_dir="models/kiana-qwen2-0.5b-lora", base_model="Qwen/Qwen2-0.5B"):
    """加载微调后的模型"""
    print(f"加载基础模型：{base_model}")
    print(f"加载 LoRA 权重：{model_dir}")
    print()
    
    # 检查 CUDA 可用性
    if torch.cuda.is_available():
        device = torch.device("cuda")
        print(f"CUDA 可用：{torch.cuda.get_device_name(0)}")
    else:
        device = torch.device("cpu")
        print("CUDA 不可用，使用 CPU 运行")
    print()
    
    tokenizer = AutoTokenizer.from_pretrained(
        base_model,
        trust_remote_code=True
    )
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    
    base_model_obj = AutoModelForCausalLM.from_pretrained(
        base_model,
        torch_dtype=torch.float32,
        trust_remote_code=True
    )
    
    model = PeftModel.from_pretrained(base_model_obj, model_dir)
    model = model.to(device)
    model = model.eval()
    
    print(f"模型加载完成!")
    print(f"设备：{next(model.parameters()).device}")
    print()
    
    return model, tokenizer


def clean_response(response):
    """清理回复中的重复 assistant 标签和多余内容"""
    if not response:
        return ""
    
    # 方法 1: 如果回复以 assistant 开头（不区分大小写），去掉
    response = re.sub(r'^(assistant|Assistant)\s*:?\s*', '', response, flags=re.IGNORECASE)
    
    # 方法 2: 去掉所有 assistant 标签及其后的冒号（模型可能会重复生成）
    response = re.sub(r'\s*(assistant|Assistant)\s*:?\s*', ' ', response, flags=re.IGNORECASE)
    
    # 方法 3: 去掉 Human 标签
    response = re.sub(r'\s*(human|Human)\s*:?\s*', ' ', response, flags=re.IGNORECASE)
    
    # 方法 4: 如果回复中包含 user 标签，截断到第一个 user 之前
    user_match = re.search(r'\s*(user|User)\s*', response, flags=re.IGNORECASE)
    if user_match:
        response = response[:user_match.start()]
    
    # 清理多余的空白
    response = re.sub(r'\s+', ' ', response).strip()
    
    return response


def generate_kiana_response(model, tokenizer, question, max_new_tokens=150):
    """生成琪亚娜的回复"""
    
    # 获取模型所在设备
    device = next(model.parameters()).device
    
    # 构建对话格式
    messages = [
        {"role": "user", "content": question}
    ]
    
    text = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True
    )
    
    inputs = tokenizer(text, return_tensors="pt")
    inputs = {k: v.to(device) for k, v in inputs.items()}
    input_len = inputs["input_ids"].shape[1]
    
    # 生成回复
    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            temperature=0.7,
            top_p=0.9,
            top_k=50,
            do_sample=True,
            pad_token_id=tokenizer.eos_token_id,
            eos_token_id=tokenizer.eos_token_id,
            repetition_penalty=1.2,  # 增加重复惩罚
            no_repeat_ngram_size=3,  # 禁止 3-gram 重复
        )
    
    # 只解码新生成的部分
    new_tokens = outputs[0][input_len:]
    raw_response = tokenizer.decode(new_tokens, skip_special_tokens=True).strip()
    
    # 清理回复
    cleaned_response = clean_response(raw_response)
    
    return raw_response, cleaned_response


def test_kiana(model, tokenizer, questions=None):
    """测试琪亚娜的对话效果"""
    
    if questions is None:
        questions = [
            "琪亚娜，你今天心情怎么样？",
            "你和芽衣现在关系怎么样？",
            "姬子老师的事情，你现在怎么看？",
            "琪亚娜你真是个笨蛋",
            "在月球上一个人，会想念地球吗？",
        ]
    
    print("=" * 60)
    print("  琪亚娜 AI 对话测试 - 优化版")
    print("=" * 60)
    print()
    
    for i, question in enumerate(questions, 1):
        print(f"【测试 {i}】")
        print(f"问题: {question}")
        print("-" * 40)
        
        raw_response, cleaned_response = generate_kiana_response(model, tokenizer, question)
        
        print(f"原始回复: {raw_response[:100]}...")
        print(f"清理后: {cleaned_response}")
        print()


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="测试微调后的琪亚娜模型")
    parser.add_argument("--model_dir", type=str, default="models/kiana-qwen2-0.5b-lora")
    parser.add_argument("--base_model", type=str, default="Qwen/Qwen2-0.5B")
    parser.add_argument("--questions", nargs="+", default=None)
    args = parser.parse_args()
    
    model, tokenizer = load_model(args.model_dir, args.base_model)
    test_kiana(model, tokenizer, args.questions)


if __name__ == "__main__":
    main()
