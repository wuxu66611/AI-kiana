"""
从崩坏三全剧情数据集中提取琪亚娜对话，生成训练数据
"""
import json
from collections import defaultdict

print("=== 提取琪亚娜对话数据 ===\n")

# 读取数据
with open(r"G:\123\HonkaiImpact3rdDialog-main\data\honkai_impact_3rd_chinese_corpus.jsonl", "r", encoding="utf-8") as f:
    lines = [json.loads(line) for line in f if line.strip()]

print(f"原始数据: {len(lines)} 条\n")

# 琪亚娜的各种称呼
KIANA_NAMES = {"琪亚娜", "琪亚娜。", "Kiana"}

# 提取琪亚娜参与的对话
kiana_utterances = []
for line in lines:
    role = line.get("role", "")
    if role in KIANA_NAMES:
        content = line.get("content", "").strip()
        if len(content) > 3:  # 过滤掉太短的
            kiana_utterances.append(line)

print(f"琪亚娜发言: {len(kiana_utterances)} 条")

# 构建训练数据：找到每句琪亚娜回复前的对话上下文
training_pairs = []

for i, line in enumerate(lines):
    role = line.get("role", "")
    if role not in KIANA_NAMES:
        continue
    
    kiana_content = line.get("content", "").strip()
    if len(kiana_content) < 4:
        continue
    
    # 往前找最近的非琪亚娜、非系统发言
    user_input = ""
    speaker = ""
    for j in range(i - 1, max(0, i - 8), -1):
        prev = lines[j]
        prev_role = prev.get("role", "")
        prev_type = prev.get("type", "")
        
        # 跳过 narration、系统提示、未知角色
        if prev_type == "narration":
            continue
        if prev_role in ["系统", "<unknown>", "narration", ""]:
            continue
        if prev_role in KIANA_NAMES:
            continue
        
        prev_content = prev.get("content", "").strip()
        if len(prev_content) > 3:
            user_input = prev_content
            speaker = prev_role
            break
    
    if user_input:
        training_pairs.append({
            "instruction": user_input,
            "output": kiana_content,
            "speaker": speaker,
            "chapter": line.get("chapter", ""),
            "utter_id": line.get("utter_id", "")
        })

print(f"训练对话对: {len(training_pairs)} 组\n")

# 过滤掉低质量数据
def is_quality_data(pair):
    """检查数据质量"""
    instruction = pair["instruction"]
    output = pair["output"]
    
    # 过滤掉太短的
    if len(instruction) < 3 or len(output) < 3:
        return False
    
    # 过滤掉琪亚娜的回复只是自己名字的
    if output in ["琪亚娜", "琪亚娜。", "我是琪亚娜"]:
        return False
    
    # 过滤掉系统命令类
    if "点击" in instruction or "前往" in instruction:
        return False
    
    return True

filtered_pairs = [p for p in training_pairs if is_quality_data(p)]
print(f"过滤后: {len(filtered_pairs)} 组\n")

# 去重
seen = set()
unique_pairs = []
for pair in filtered_pairs:
    key = (pair["instruction"], pair["output"])
    if key not in seen:
        seen.add(key)
        unique_pairs.append(pair)

print(f"去重后: {len(unique_pairs)} 组\n")

# 按对话对象分组统计
speaker_stats = defaultdict(int)
for pair in unique_pairs:
    speaker_stats[pair["speaker"]] += 1

print("=== 对话对象分布 ===")
for speaker, count in sorted(speaker_stats.items(), key=lambda x: -x[1])[:15]:
    print(f"  {speaker}: {count} 条")

# 导出训练数据
output_dir = r"g:\123\AIChat\Kiana\data\training"
import os
os.makedirs(output_dir, exist_ok=True)

# JSONL 格式（用于微调）
with open(os.path.join(output_dir, "kiana_training.jsonl"), "w", encoding="utf-8") as f:
    for pair in unique_pairs:
        record = {
            "instruction": pair["instruction"],
            "output": pair["output"]
        }
        f.write(json.dumps(record, ensure_ascii=False) + "\n")

# 带上下文的完整格式
full_data = []
for pair in unique_pairs:
    full_data.append({
        "instruction": pair["instruction"],
        "output": pair["output"],
        "context": {
            "speaker": pair["speaker"],
            "chapter": pair["chapter"]
        }
    })

with open(os.path.join(output_dir, "kiana_training_full.json"), "w", encoding="utf-8") as f:
    json.dump(full_data, f, ensure_ascii=False, indent=2)

print(f"\n=== 输出文件 ===")
print(f"  {output_dir}/kiana_training.jsonl")
print(f"  {output_dir}/kiana_training_full.json")

# 打印示例
print(f"\n=== 训练数据示例 (前5条) ===\n")
for i, pair in enumerate(unique_pairs[:5], 1):
    print(f"【示例 {i}】")
    print(f"说话人: {pair['speaker']}")
    print(f"用户: {pair['instruction']}")
    print(f"琪亚娜: {pair['output']}")
    print(f"来源: {pair['chapter']}")
    print("-" * 60)
