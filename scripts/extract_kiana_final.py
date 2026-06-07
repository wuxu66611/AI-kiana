"""
从崩坏三全剧情数据集中提取琪亚娜对话，生成高质量训练数据
"""
import json
from collections import defaultdict
import os

print("=== 提取琪亚娜对话数据 ===\n")

# 读取数据
with open(r"G:\123\HonkaiImpact3rdDialog-main\data\honkai_impact_3rd_chinese_corpus.jsonl", "r", encoding="utf-8") as f:
    lines = [json.loads(line) for line in f if line.strip()]

print(f"原始数据: {len(lines)} 条\n")

# 琪亚娜的各种称呼
KIANA_NAMES = {"琪亚娜", "琪亚娜。", "Kiana"}

# 需要过滤的低质量回复模式
BAD_PATTERNS = [
    "琪亚娜",        # 只是说自己名字
    "琪亚娜。",
    "我是琪亚娜",
    "嗯？",          # 太短的疑问
    "啊……",
    "好，现在就",    # 太通用的回复
    "没事没事",      # 太简单的
]

# 需要过滤的系统/剧情指令
BAD_INSTRUCTIONS = [
    "点击",
    "前往",
    "踩到附近",
    "继续前进",
    "准备着舰",
]

# 构建训练数据
training_pairs = []

for i, line in enumerate(lines):
    role = line.get("role", "")
    if role not in KIANA_NAMES:
        continue
    
    kiana_content = line.get("content", "").strip()
    
    # 基本过滤
    if len(kiana_content) < 4:
        continue
    
    # 过滤掉只是说自己名字的
    if kiana_content in ["琪亚娜", "琪亚娜。", "我是琪亚娜"]:
        continue
    
    # 过滤掉太短的
    if len(kiana_content) < 6:
        continue
    
    # 往前找最近的非琪亚娜、非系统发言作为输入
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
    
    if not user_input:
        continue
    
    # 过滤掉系统指令类输入
    if any(pat in user_input for pat in BAD_INSTRUCTIONS):
        continue
    
    # 过滤掉太短的输入
    if len(user_input) < 4:
        continue
    
    training_pairs.append({
        "instruction": user_input,
        "output": kiana_content,
        "speaker": speaker,
        "chapter": line.get("chapter", ""),
        "utter_id": line.get("utter_id", "")
    })

print(f"初步提取: {len(training_pairs)} 组")

# 去重
seen = set()
unique_pairs = []
for pair in training_pairs:
    key = (pair["instruction"], pair["output"])
    if key not in seen:
        seen.add(key)
        unique_pairs.append(pair)

print(f"去重后: {len(unique_pairs)} 组\n")

# 按说话人统计
speaker_stats = defaultdict(int)
for pair in unique_pairs:
    speaker_stats[pair["speaker"]] += 1

print("=== 对话对象分布 (TOP10) ===")
for speaker, count in sorted(speaker_stats.items(), key=lambda x: -x[1])[:10]:
    print(f"  {speaker}: {count} 条")

# 输出目录
output_dir = r"g:\123\AIChat\Kiana\data\training"
os.makedirs(output_dir, exist_ok=True)

# 1. JSONL 格式 (用于微调)
with open(os.path.join(output_dir, "kiana_training.jsonl"), "w", encoding="utf-8") as f:
    for pair in unique_pairs:
        record = {
            "instruction": pair["instruction"],
            "output": pair["output"]
        }
        f.write(json.dumps(record, ensure_ascii=False) + "\n")

# 2. 带上下文完整格式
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

# 3. 统计信息
stats = {
    "total_lines": len(lines),
    "kiana_utterances": len(unique_pairs),
    "speaker_distribution": dict(sorted(speaker_stats.items(), key=lambda x: -x[1])),
}
with open(os.path.join(output_dir, "kiana_stats.json"), "w", encoding="utf-8") as f:
    json.dump(stats, f, ensure_ascii=False, indent=2)

print(f"\n=== 输出文件 ===")
print(f"  {output_dir}/kiana_training.jsonl    ({len(unique_pairs)} 条)")
print(f"  {output_dir}/kiana_training_full.json")
print(f"  {output_dir}/kiana_stats.json")

# 打印高质量示例
print(f"\n=== 高质量对话示例 ===\n")
high_quality = [p for p in unique_pairs if len(p["output"]) > 15][:10]
for i, pair in enumerate(high_quality, 1):
    print(f"【示例 {i}】 (来自: {pair['speaker']})")
    print(f"  用户: {pair['instruction']}")
    print(f"  琪亚娜: {pair['output']}")
    print()
