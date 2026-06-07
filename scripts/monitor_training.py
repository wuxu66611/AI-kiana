"""
琪亚娜 AI 训练监控器 - 简洁版
实时显示训练进度、Loss、学习率等信息
"""
import os
import re
import time

def clear_screen():
    os.system("cls" if os.name == "nt" else "clear")

def parse_log(file_path):
    """解析日志文件"""
    if not os.path.exists(file_path):
        return None, None
    
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
    except:
        return None, None
    
    metrics = {}
    progress = {}
    
    # 查找所有 metrics 行
    for line in content.split('\n'):
        if "'loss':" in line and "'epoch':" in line:
            try:
                loss_m = re.search(r"'loss':\s*([\d.]+)", line)
                grad_m = re.search(r"'grad_norm':\s*([\d.]+)", line)
                lr_m = re.search(r"'learning_rate':\s*([\deE\-+.]+)", line)
                epoch_m = re.search(r"'epoch':\s*([\d.]+)", line)
                
                if loss_m and epoch_m:
                    metrics = {
                        "loss": float(loss_m.group(1)),
                        "grad_norm": float(grad_m.group(1)) if grad_m else 0,
                        "learning_rate": float(lr_m.group(1)) if lr_m else 0,
                        "epoch": float(epoch_m.group(1)),
                    }
            except:
                continue
    
    # 查找进度条
    for line in content.split('\n'):
        pct_m = re.match(r"\s*(\d+)%", line)
        if pct_m and "/" in line and "[" in line:
            try:
                nums = re.search(r"(\d+)/(\d+)", line)
                time_m = re.search(r"\[(\d+:\d+)<(\d+:\d+)", line)
                speed_m = re.search(r"([\d.]+)s/it", line)
                
                if nums:
                    progress = {
                        "percent": int(pct_m.group(1)),
                        "current": int(nums.group(1)),
                        "total": int(nums.group(2)),
                        "elapsed": time_m.group(1) if time_m else "--:--",
                        "remaining": time_m.group(2) if time_m else "--:--",
                        "speed": float(speed_m.group(1)) if speed_m else 0,
                    }
            except:
                continue
    
    return metrics, progress


def main():
    log_file = "models/kiana-qwen2-0.5b-lora/training.log"
    checkpoint_dir = "models/kiana-qwen2-0.5b-lora"
    
    start_time = time.time()
    last_metrics = {}
    last_progress = {}
    
    while True:
        try:
            metrics, progress = parse_log(log_file)
            
            if metrics:
                last_metrics = metrics
            if progress:
                last_progress = progress
            
            clear_screen()
            
            # 标题
            print("=" * 62)
            print("         琪亚娜 AI - LoRA 训练监控器")
            print("=" * 62)
            print()
            
            # 训练指标
            if last_metrics:
                epoch = last_metrics.get("epoch", 0)
                loss = last_metrics.get("loss", 0)
                lr = last_metrics.get("learning_rate", 0)
                grad = last_metrics.get("grad_norm", 0)
                
                if loss < 2.0:
                    loss_status = "优秀"
                elif loss < 3.0:
                    loss_status = "良好"
                else:
                    loss_status = "训练中"
                
                print(f"  当前 Epoch : {epoch:.4f}")
                print(f"  Loss       : {loss:.4f}  ({loss_status})")
                print(f"  学习率     : {lr:.6e}")
                print(f"  梯度范数   : {grad:.4f}")
            else:
                print("  等待训练数据...")
            
            print()
            
            # 进度条
            if last_progress:
                pct = last_progress.get("percent", 0)
                cur = last_progress.get("current", 0)
                tot = last_progress.get("total", 0)
                rem = last_progress.get("remaining", "--:--")
                spd = last_progress.get("speed", 0)
                
                bar_len = 44
                filled = int(bar_len * pct / 100)
                bar = "#" * filled + "-" * (bar_len - filled)
                
                print(f"  进度:")
                print(f"  [{bar}] {pct}%")
                print(f"  {cur}/{tot} 步 | 剩余: {rem} | 速度: {spd:.2f}s/步")
            else:
                print("  进度: 等待进度信息...")
            
            print()
            
            # 检查点
            checkpoints = []
            if os.path.exists(checkpoint_dir):
                for item in os.listdir(checkpoint_dir):
                    if item.startswith("checkpoint-"):
                        try:
                            step = int(item.split("-")[1])
                            checkpoints.append(step)
                        except:
                            pass
            
            if checkpoints:
                checkpoints.sort()
                print(f"  检查点: Step {', '.join(str(s) for s in checkpoints[-3:])}")
            
            print()
            
            # 底部
            elapsed = int(time.time() - start_time)
            mins, secs = divmod(elapsed, 60)
            print(f"  已运行: {mins}分{secs}秒 | 刷新: 2秒 | Ctrl+C 退出")
            
            time.sleep(2)
            
        except KeyboardInterrupt:
            print("\n\n  监控器已停止")
            break
        except Exception as e:
            time.sleep(2)


if __name__ == "__main__":
    main()
