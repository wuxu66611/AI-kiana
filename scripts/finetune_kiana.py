"""
琪亚娜对话数据 LoRA 微调脚本

使用 LoRA（非 QLoRA），兼容 Windows + RTX 5050
模型选择: Qwen/Qwen2-0.5B (约 1GB 显存)

使用方法:
    python scripts/finetune_kiana.py
    python scripts/finetune_kiana.py --epochs 3
    python scripts/finetune_kiana.py --model_name Qwen/Qwen2-1.5B-Instruct
"""

import os
import json
import argparse

# Force CPU - RTX 5050 not supported by stable PyTorch
os.environ["CUDA_VISIBLE_DEVICES"] = ""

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
    print(f"加载数据: {data_path}")
    data = []
    with open(data_path, "r", encoding="utf-8") as f:
        for line in f:
            item = json.loads(line)
            data.append(item)
    print(f"加载 {len(data)} 条训练数据")
    return data


def prepare_dataset(data, tokenizer, max_length=512):
    """预处理"""
    def tokenize_fn(example):
        text = tokenizer.apply_chat_template(
            example["messages"],
            tokenize=False,
            add_generation_prompt=False
        )
        tokenized = tokenizer(
            text,
            max_length=max_length,
            truncation=True,
            padding=False,
        )
        tokenized["labels"] = tokenized["input_ids"].copy()
        return tokenized

    dataset = Dataset.from_list(data)
    dataset = dataset.map(tokenize_fn, remove_columns=dataset.column_names)
    dataset = dataset.shuffle(seed=42)
    return dataset


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model_name", type=str, default=None)
    parser.add_argument("--data_path", type=str, default="data/training/kiana_training_chatml.jsonl")
    parser.add_argument("--output_dir", type=str, default=None)
    parser.add_argument("--epochs", type=int, default=1)
    parser.add_argument("--batch_size", type=int, default=1)
    parser.add_argument("--lr", type=float, default=2e-4)
    parser.add_argument("--max_length", type=int, default=256)
    parser.add_argument("--grad_accum", type=int, default=2)
    parser.add_argument("--dry_run", action="store_true")
    args = parser.parse_args()

    has_cuda = False  # Force CPU
    device = "cpu"

    print("=" * 60)
    print("  琪亚娜 AI - LoRA 微调 (CPU)")
    print("=" * 60)
    print("设备: CPU")
    print("注意: RTX 5050 架构暂不被 PyTorch 稳定版支持")

    # 自动选择模型
    if args.model_name:
        model_name = args.model_name
    elif has_cuda:
        model_name = "Qwen/Qwen2-0.5B"
    else:
        model_name = "Qwen/Qwen2-0.5B"

    output_dir = args.output_dir or f"./models/kiana-{model_name.split('/')[-1].lower()}-lora"

    print(f"\n模型: {model_name}")
    print(f"数据: {args.data_path}")
    print(f"输出: {output_dir}")
    print(f"Epochs: {args.epochs}")
    print("=" * 60)

    if args.dry_run:
        print("\n配置已显示，使用 --dry_run 跳过训练")
        return

    # 加载 Tokenizer
    print("\n[1/4] 加载 Tokenizer...")
    tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    # 加载数据
    data = load_data(args.data_path)
    dataset = prepare_dataset(data, tokenizer, args.max_length)
    print(f"数据集大小: {len(dataset)}")

    # 加载模型 (强制 CPU)
    print("\n[2/4] 加载模型...")
    dtype = torch.float32  # CPU 使用 float32
    model = AutoModelForCausalLM.from_pretrained(
        model_name,
        torch_dtype=dtype,
        device_map=None,  # 不自动映射，手动放 CPU
        trust_remote_code=True,
    )
    model = model.cpu()  # 确保在 CPU 上

    # 配置 LoRA
    print("\n[3/4] 配置 LoRA...")
    lora_config = LoraConfig(
        r=16,
        lora_alpha=32,
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
    )

    model = get_peft_model(model, lora_config)
    model.print_trainable_parameters()

    # 训练参数
    print("\n[4/4] 开始训练...\n")
    training_args = TrainingArguments(
        output_dir=output_dir,
        num_train_epochs=args.epochs,
        per_device_train_batch_size=args.batch_size,
        gradient_accumulation_steps=args.grad_accum,
        learning_rate=args.lr,
        warmup_ratio=0.03,
        fp16=False,
        bf16=False,
        use_cpu=True,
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
    print(f"\n保存 LoRA 权重到: {output_dir}")
    trainer.save_model(output_dir)
    tokenizer.save_pretrained(output_dir)

    print("\n" + "=" * 60)
    print("  训练完成！")
    print(f"  输出目录: {output_dir}")
    print("=" * 60)


if __name__ == "__main__":
    main()
