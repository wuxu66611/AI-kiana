# Python 3.10 + PyTorch GPU 升级指南

## 当前状态
✅ Python 3.10.11 已安装  
✅ PyTorch 2.5.1+cu124 下载完成（需要手动安装）  
⚠️ 由于 sandbox 权限限制，需要在本地手动完成安装

## 手动安装步骤

### 步骤 1: 打开新的 PowerShell 窗口
**重要：** 不要在这个环境中运行，打开一个新的 PowerShell 窗口

### 步骤 2: 创建虚拟环境
```powershell
cd G:\123\AIChat\Kiana

# 使用 Python 3.10 创建虚拟环境
py -3.10 -m venv venv_gpu
```

### 步骤 3: 激活虚拟环境
```powershell
# 激活环境
.\venv_gpu\Scripts\Activate.ps1

# 验证 Python 版本
python --version  # 应该显示 Python 3.10.11
```

### 步骤 4: 升级 pip
```powershell
python -m pip install --upgrade pip
```

### 步骤 5: 安装 PyTorch（支持 RTX 5050）
```powershell
# 安装 PyTorch 2.5.1+cu124（支持 sm_120）
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu124
```

### 步骤 6: 安装其他依赖
```powershell
pip install transformers peft accelerate bitsandbytes
```

### 步骤 7: 验证 GPU 支持
```powershell
python -c "import torch; print(f'CUDA: {torch.cuda.is_available()}'); print(f'Device: {torch.cuda.get_device_name(0) if torch.cuda.is_available() else \"CPU\"}')"
```

**期望输出：**
```
CUDA: True
Device: NVIDIA GeForce RTX 5050 Laptop GPU
```

### 步骤 8: 运行测试脚本
```powershell
python scripts/test_kiana_model.py
```

## 快速安装（一键脚本）

创建一个 PowerShell 脚本 `install_gpu_env.ps1`：

```powershell
# install_gpu_env.ps1
Write-Host "=== 创建 GPU 环境 ===" -ForegroundColor Green

cd G:\123\AIChat\Kiana

# 创建虚拟环境
Write-Host "创建虚拟环境..." -ForegroundColor Yellow
py -3.10 -m venv venv_gpu

# 激活环境
Write-Host "激活虚拟环境..." -ForegroundColor Yellow
.\venv_gpu\Scripts\Activate.ps1

# 升级 pip
Write-Host "升级 pip..." -ForegroundColor Yellow
python -m pip install --upgrade pip

# 安装 PyTorch
Write-Host "安装 PyTorch (GPU 版本)... 这可能需要几分钟" -ForegroundColor Yellow
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu124

# 安装其他依赖
Write-Host "安装其他依赖..." -ForegroundColor Yellow
pip install transformers peft accelerate bitsandbytes

# 验证
Write-Host "`n=== 验证安装 ===" -ForegroundColor Green
python -c "import torch; print(f'CUDA: {torch.cuda.is_available()}'); print(f'Device: {torch.cuda.get_device_name(0) if torch.cuda.is_available() else \"CPU\"}')"

Write-Host "`n=== 安装完成! ===" -ForegroundColor Green
Write-Host "运行测试：python scripts/test_kiana_model.py" -ForegroundColor Cyan
```

然后执行：
```powershell
.\install_gpu_env.ps1
```

## 预期效果

### 升级前：
```
设备：cpu
CUDA 不可用，使用 CPU 运行
```

### 升级后：
```
CUDA 可用：NVIDIA GeForce RTX 5050 Laptop GPU
设备：cuda:0
```

**速度提升：** 预计推理速度提升 10-20 倍！

## 故障排查

### 问题 1: 权限错误
如果遇到权限错误，以**管理员身份**运行 PowerShell

### 问题 2: 虚拟环境无法激活
执行：`Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`

### 问题 3: CUDA 不可用
检查：
```powershell
nvidia-smi  # 查看 NVIDIA 驱动
python -c "import torch; print(torch.version.cuda)"  # 查看 CUDA 版本
```

## 清理（如果需要）

如果安装失败，清理环境：
```powershell
# 删除虚拟环境
Remove-Item -Recurse -Force venv_gpu

# 删除用户安装的包
pip uninstall torch torchvision torchaudio transformers peft accelerate bitsandbytes
```
