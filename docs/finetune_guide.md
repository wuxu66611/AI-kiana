# 琪亚娜 AI 聊天机器人 - 云端微调指南

你的本地电脑没有 NVIDIA GPU，推荐使用云端 GPU 进行微调。

## 推荐方案

### 方案一：阿里云 PAI-DSW（推荐，国内）
1. 注册阿里云账号：https://www.aliyun.com/product/pai/dsw
2. 创建 GPU 实例（至少 16GB 显存，推荐 V100 或 A10）
3. 上传数据文件：
   - `data/training/kiana_training_chatml.jsonl`
   - `scripts/finetune_kiana_cloud.py`
4. 运行：`python scripts/finetune_kiana_cloud.py`

### 方案二：Google Colab（免费）
1. 打开：https://colab.research.google.com/
2. 上传 `finetune_kiana_cloud.py` 和训练数据
3. 选择 GPU 运行时（T4 免费）
4. 安装依赖：`pip install peft transformers accelerate datasets`
5. 运行脚本

### 方案三：AutoDL（便宜）
1. 注册：https://www.autodl.com/
2. 租用 GPU 实例（约 1-2 元/小时）
3. 上传数据并运行

## 快速开始（Colab）

```python
# 1. 挂载 Google Drive（可选，用于保存模型）
from google.colab import drive
drive.mount('/content/drive')

# 2. 安装依赖
!pip install peft transformers accelerate datasets -q

# 3. 下载训练数据（从你的项目上传）
# 将 kiana_training_chatml.jsonl 上传到 Colab

# 4. 运行微调
!python finetune_kiana_cloud.py --epochs 2 --output_dir ./kiana-lora

# 5. 保存到 Drive
!cp -r ./kiana-lora /content/drive/MyDrive/
```

## 训练完成后

微调完成后，你会得到一个 LoRA 权重文件夹（包含 `adapter_model.bin` 和 `adapter_config.json`）。

加载微调后的模型：

```python
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel

# 加载基础模型
base_model = AutoModelForCausalLM.from_pretrained("Qwen/Qwen2-0.5B")
tokenizer = AutoTokenizer.from_pretrained("Qwen/Qwen2-0.5B")

# 加载 LoRA 权重
model = PeftModel.from_pretrained(base_model, "./kiana-lora")

# 测试对话
messages = [
    {"role": "user", "content": "[芽衣] 琪亚娜，今天想吃什么？"}
]
text = tokenizer.apply_chat_template(messages, tokenize=False)
inputs = tokenizer(text, return_tensors="pt")
outputs = model.generate(**inputs, max_new_tokens=100)
print(tokenizer.decode(outputs[0], skip_special_tokens=True))
```

## 本地集成

将微调后的 LoRA 权重放到 `models/kiana-lora/` 目录，然后在 `main.py` 中加载：

```python
# 在 llm.py 中
from peft import PeftModel

model = PeftModel.from_pretrained(
    AutoModelForCausalLM.from_pretrained("Qwen/Qwen2-0.5B"),
    "models/kiana-lora"
)
```
