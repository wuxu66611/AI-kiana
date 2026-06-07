"""
云端微调脚本（兼容 Colab / PAI-DSW / AutoDL）

使用方法:
    python finetune_kiana_cloud.py

自动检测:
- 有 GPU -> 使用 QLoRA + 大模型
- 无 GPU -> 使用 LoRA + 小模型
"""

import os
import json
import argparse
from collections import defaultdict

import torch
from datasets import Dataset
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    TrainingArguments,
    Trainer,
    DataCollatorForSeq2Seq,
)
from peft import LoraConfig, get_peft_model


def load_data(data_path):
    """加载训练数据"""
    with open(data_path, "r", encoding="utf-8") as f:
        data = [json.loads(line) for line in f if line.strip()]
    return data


def prepare_dataset(data, tokenizer, max_length=512):
    """预处理"""
    def tokenize_fn(example):
        text = tokenizer.apply_chat_template(
            example["messages"],
            tokenize=False,
            add_generation_prompt=False
        )
        tokenized = tokenizer(text, max_length=max_length, truncation=True)
        tokenized["labels"] = tokenized["input_ids"].copy()
        return tokenized
    
    dataset = Dataset.from_list(data)
    dataset = dataset.map(tokenize_fn, remove_columns=dataset.column_names)
    return dataset


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data_path", type=str, default="kiana_training_chatml.jsonl")
    parser.add_argument("--output_dir", type=str, default="./kiana-lora")
    parser.add_argument("--model_name", type=str, default=None)
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--batch_size", type=int, default=1)
    parser.add_argument("--lr", type=float, default=2e-4)
    parser.add_argument("--max_length", type=int, default=512)
    args = parser.parse_args()
    
    has_cuda = torch.cuda.is_available()
    
    print("=" * 60)
    print("  琪亚娜 AI - 云端 LoRA 微调")
    print("=" * 60)
    print(f"设备: {'CUDA' if has_cuda else 'CPU'}")
    
    if has_cuda:
        print(f"GPU: {torch.cuda.get_device_name(0)}")
        print(f"显存: {torch.cuda.get_device_properties(0).total_memory / 1024**3:.1f} GB")
    
    # 自动选择模型
    model_name = args.model_name or ("Qwen/Qwen2-7B-Instruct" if has_cuda else "Qwen/Qwen2-0.5B")
    print(f"模型: {model_name}")
    print(f"数据: {args.data_path}")
    print(f"输出: {args.output_dir}")
    print("=" * 60)
    
    # 加载 Tokenizer
    print("\n[1/4] 加载 Tokenizer...")
    tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    
    # 加载数据
    data = load_data(args.data_path)
    print(f"数据量: {len(data)} 条")
    dataset = prepare_dataset(data, tokenizer, args.max_length)
    
    # 加载模型
    print("\n[2/4] 加载模型...")
    model = AutoModelForCausalLM.from_pretrained(
        model_name,
        torch_dtype=torch.float16 if has_cuda else torch.float32,
        device_map="auto" if has_cuda else "cpu",
        trust_remote_code=True,
    )
    
    # LoRA 配置
    print("\n[3/4] 配置 LoRA...")
    lora_config = LoraConfig(
        r=16, lora_alpha=32,
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj"],
        lora_dropout=0.05, task_type="CAUSAL_LM",
    )
    model = get_peft_model(model, lora_config)
    model.print_trainable_parameters()
    
    # 训练
    print("\n[4/4] 开始训练...\n")
    training_args = TrainingArguments(
        output_dir=args.output_dir,
        num_train_epochs=args.epochs,
        per_device_train_batch_size=args.batch_size,
        gradient_accumulation_steps=4,
        learning_rate=args.lr,
        warmup_ratio=0.03,
        fp16=has_cuda,
        logging_steps=10,
        save_steps=50,
        save_total_limit=3,
        remove_unused_columns=False,
        report_to="none",
    )
    
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=dataset,
        data_collator=DataCollatorForSeq2Seq(tokenizer, padding=True),
    )
    
    trainer.train()
    
    # 保存
    print(f"\n保存到: {args.output_dir}")
    trainer.save_model(args.output_dir)
    tokenizer.save_pretrained(args.output_dir)
    
    print("\n" + "=" * 60)
    print("  训练完成！")
    print(f"  权重: {args.output_dir}")
    print("=" * 60)


if __name__ == "__main__":
    main()
