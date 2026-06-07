"""
Step 1 & 2: 数据清洗 + 对话增强
"""
import json
import os
from collections import defaultdict

print("=== 琪亚娜对话数据：清洗 + 增强 ===\n")

# 读取原始数据
with open(r"G:\123\HonkaiImpact3rdDialog-main\data\honkai_impact_3rd_chinese_corpus.jsonl", "r", encoding="utf-8") as f:
    lines = [json.loads(line) for line in f if line.strip()]

print(f"原始数据: {len(lines)} 条\n")

KIANA_NAMES = {"琪亚娜", "琪亚娜。", "Kiana"}

# 过滤规则
BAD_INSTRUCTIONS = [
    "点击", "前往", "踩到", "继续前进", "准备着舰", "前往地面",
    "前往发光处", "和无人机会合", "继续任务", "开始战斗",
    "请", "选择", "选项", "输入", "按", "键",
]

BAD_KIANA_PATTERNS = [
    "琪亚娜", "琪亚娜。", "我是琪亚娜",
]

def clean_text(text):
    """清洗文本"""
    text = text.strip()
    # 移除括号内的动作描写
    import re
    text = re.sub(r'（[^）]*）', '', text).strip()
    text = re.sub(r'\([^)]*\)', '', text).strip()
    return text

# 提取和清洗
training_pairs = []
speaker_stats = defaultdict(int)

for i, line in enumerate(lines):
    role = line.get("role", "")
    if role not in KIANA_NAMES:
        continue
    
    kiana_content = clean_text(line.get("content", ""))
    
    # 过滤琪亚娜的低质量回复
    if len(kiana_content) < 6:
        continue
    if any(kiana_content.startswith(p) for p in BAD_KIANA_PATTERNS):
        continue
    if "..." in kiana_content and len(kiana_content) < 10:
        continue
    
    # 往前找对话上下文
    user_input = ""
    speaker = ""
    context_lines = []
    
    for j in range(i - 1, max(0, i - 10), -1):
        prev = lines[j]
        prev_role = prev.get("role", "")
        prev_type = prev.get("type", "")
        
        if prev_type == "narration":
            continue
        if prev_role in ["系统", "<unknown>", "narration", ""]:
            continue
        if prev_role in KIANA_NAMES:
            continue
        
        prev_content = clean_text(prev.get("content", ""))
        if len(prev_content) > 4:
            user_input = prev_content
            speaker = prev_role
            break
    
    if not user_input:
        continue
    
    # 过滤系统指令类输入
    if any(pat in user_input for pat in BAD_INSTRUCTIONS):
        continue
    if len(user_input) < 5:
        continue
    
    # 再往前找一句，构建更丰富的上下文
    prev_context = ""
    for j2 in range(i - 1, max(0, i - 12), -1):
        prev2 = lines[j2]
        prev2_role = prev2.get("role", "")
        prev2_type = prev2.get("type", "")
        
        if prev2_type == "narration" or prev2_role in ["系统", "<unknown>", "narration", ""]:
            continue
        if prev2_role in KIANA_NAMES:
            break
        
        prev2_content = clean_text(prev2.get("content", ""))
        if len(prev2_content) > 5 and prev2_role != speaker:
            prev_context = prev2_content
            break
    
    # 构建增强格式
    # 格式1: [说话人] 对话内容 -> 琪亚娜回复
    instruction = f"[{speaker}] {user_input}"
    if prev_context:
        instruction = f"[{prev_context}]\n[{speaker}] {user_input}"
    
    training_pairs.append({
        "instruction": instruction,
        "output": kiana_content,
        "speaker": speaker,
        "prev_speaker": prev_context.split("]")[0].replace("[", "") if "] " in prev_context else "",
        "chapter": line.get("chapter", ""),
    })
    
    speaker_stats[speaker] += 1

print(f"清洗后: {len(training_pairs)} 组")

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
print("=== 对话对象分布 (TOP15) ===")
for spk, cnt in sorted(speaker_stats.items(), key=lambda x: -x[1])[:15]:
    print(f"  {spk}: {cnt} 条")

# 输出目录
output_dir = r"g:\123\AIChat\Kiana\data\training"
os.makedirs(output_dir, exist_ok=True)

# 输出1: JSONL 格式 (带说话人标签)
with open(os.path.join(output_dir, "kiana_training_v2.jsonl"), "w", encoding="utf-8") as f:
    for pair in unique_pairs:
        record = {
            "instruction": pair["instruction"],
            "output": pair["output"],
            "metadata": {
                "speaker": pair["speaker"],
                "chapter": pair["chapter"]
            }
        }
        f.write(json.dumps(record, ensure_ascii=False) + "\n")

# 输出2: 标准微调格式 (Alpaca-style)
alpaca_data = []
for pair in unique_pairs:
    alpaca_data.append({
        "instruction": pair["instruction"],
        "input": "",
        "output": pair["output"]
    })

with open(os.path.join(output_dir, "kiana_training_alpaca.json"), "w", encoding="utf-8") as f:
    json.dump(alpaca_data, f, ensure_ascii=False, indent=2)

# 输出3: 对话式格式 (ChatML)
chatml_data = []
for pair in unique_pairs:
    chatml_data.append({
        "messages": [
            {"role": "user", "content": pair["instruction"]},
            {"role": "assistant", "content": pair["output"]}
        ]
    })

with open(os.path.join(output_dir, "kiana_training_chatml.jsonl"), "w", encoding="utf-8") as f:
    for item in chatml_data:
        f.write(json.dumps(item, ensure_ascii=False) + "\n")

print(f"\n=== 输出文件 ===")
print(f"  {output_dir}/kiana_training_v2.jsonl    ({len(unique_pairs)} 条，带说话人标签)")
print(f"  {output_dir}/kiana_training_alpaca.json (Alpaca格式)")
print(f"  {output_dir}/kiana_training_chatml.jsonl (ChatML格式)")

# 打印示例
print(f"\n=== 增强后的对话示例 ===\n")
for i, pair in enumerate(unique_pairs[:5], 1):
    print(f"【示例 {i}】")
    print(f"  输入: {pair['instruction']}")
    print(f"  输出: {pair['output']}")
    print()
