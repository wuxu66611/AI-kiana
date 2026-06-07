"""
提取琪亚娜参与的对话，清洗并转换为训练格式
"""
import json
import re
from collections import defaultdict

# 读取原始数据
print("正在读取原始数据...")
lines = []
with open(r"G:\123\HonkaiImpact3rdDialog-main\data\honkai_impact_3rd_chinese_corpus.jsonl", "r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if line:
            lines.append(json.loads(line))

print(f"原始数据共 {len(lines)} 条")

# 琪亚娜的各种称呼（包括可能的变体）
KIANA_NAMES = ["琪亚娜", "琪亚娜。", "Kiana", "kiana"]

# 1. 提取琪亚娜作为发言者的对话
kiana_lines = []
for line in lines:
    role = line.get("role", "")
    if role in KIANA_NAMES:
        kiana_lines.append(line)

print(f"琪亚娜发言共 {len(kiana_lines)} 条")

# 2. 按章节分组，构建对话上下文
chapters = defaultdict(list)
for line in kiana_lines:
    chapter_id = line.get("chapter_id", 0)
    chapters[chapter_id].append(line)

print(f"涉及 {len(chapters)} 个章节")

# 3. 构建对话对（用户输入 -> 琪亚娜回复）
# 遍历原始数据，找到琪亚娜回复前的用户输入
training_data = []

for i, line in enumerate(lines):
    role = line.get("role", "")
    if role in KIANA_NAMES:
        content = line.get("content", "").strip()
        if not content:
            continue
        
        # 找到前一句非琪亚娜、非系统、非narration的对话作为用户输入
        user_input = ""
        for j in range(i - 1, max(0, i - 5), -1):  # 往前最多找5句
            prev = lines[j]
            prev_role = prev.get("role", "")
            prev_type = prev.get("type", "")
            
            if prev_type == "narration":
                continue
            if prev_role in ["系统", "<unknown>", "narration"]:
                continue
            if prev_role in KIANA_NAMES:
                continue
            
            user_input = prev.get("content", "").strip()
            break
        
        if user_input and content:
            training_data.append({
                "instruction": user_input,
                "output": content,
                "chapter": line.get("chapter", ""),
                "utter_id": line.get("utter_id", "")
            })

print(f"构建对话对 {len(training_data)} 组")

# 4. 数据清洗
def clean_text(text):
    """清洗文本"""
    # 移除多余的空白字符
    text = re.sub(r'\s+', ' ', text).strip()
    # 移除常见的UI/系统提示
    text = re.sub(r'（点击.*?）', '', text)
    text = re.sub(r'\[.*?\]', '', text)
    text = re.sub(r'【.*?】', '', text)
    return text

cleaned_data = []
for item in training_data:
    instruction = clean_text(item["instruction"])
    output = clean_text(item["output"])
    
    if instruction and output and len(instruction) > 2 and len(output) > 2:
        cleaned_data.append({
            "instruction": instruction,
            "output": output,
            "chapter": item["chapter"]
        })

print(f"清洗后剩余 {len(cleaned_data)} 组")

# 5. 去重
seen = set()
unique_data = []
for item in cleaned_data:
    key = (item["instruction"], item["output"])
    if key not in seen:
        seen.add(key)
        unique_data.append(item)

print(f"去重后剩余 {len(unique_data)} 组")

# 6. 导出为多种格式
output_dir = r"g:\123\AIChat\Kiana\data\training"
import os
os.makedirs(output_dir, exist_ok=True)

# JSONL 格式（用于微调）
with open(os.path.join(output_dir, "kiana_training.jsonl"), "w", encoding="utf-8") as f:
    for item in unique_data:
        record = {
            "instruction": item["instruction"],
            "output": item["output"]
        }
        f.write(json.dumps(record, ensure_ascii=False) + "\n")

# JSON 格式（用于查看）
with open(os.path.join(output_dir, "kiana_training.json"), "w", encoding="utf-8") as f:
    json.dump(unique_data[:100], f, ensure_ascii=False, indent=2)

# 统计信息
role_counter = defaultdict(int)
for line in lines:
    role_counter[line.get("role", "unknown")] += 1

# 按章节统计琪亚娜的对话
chapter_stats = []
for chapter_id, kiana_items in chapters.items():
    chapter_name = kiana_items[0].get("chapter", "") if kiana_items else ""
    chapter_stats.append({
        "chapter_id": chapter_id,
        "chapter_name": chapter_name,
        "count": len(kiana_items)
    })

chapter_stats.sort(key=lambda x: x["chapter_id"])

# 导出统计信息
stats = {
    "total_lines": len(lines),
    "kiana_lines": len(kiana_lines),
    "training_pairs": len(unique_data),
    "top_roles": dict(sorted(role_counter.items(), key=lambda x: -x[1])[:20]),
    "chapters_with_kiana": chapter_stats
}

with open(os.path.join(output_dir, "kiana_stats.json"), "w", encoding="utf-8") as f:
    json.dump(stats, f, ensure_ascii=False, indent=2)

print("\n=== 统计信息 ===")
print(f"原始数据总行数: {len(lines)}")
print(f"琪亚娜发言数: {len(kiana_lines)}")
print(f"训练对话对: {len(unique_data)}")
print(f"\n输出文件:")
print(f"  - {output_dir}/kiana_training.jsonl")
print(f"  - {output_dir}/kiana_training.json")
print(f"  - {output_dir}/kiana_stats.json")

# 打印前10条训练数据示例
print("\n=== 训练数据示例 ===")
for item in unique_data[:10]:
    print(f"\n用户: {item['instruction']}")
    print(f"琪亚娜: {item['output']}")
    print(f"来源: {item['chapter']}")
    print("-" * 50)
