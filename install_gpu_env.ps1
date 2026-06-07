# GPU 环境一键安装脚本
# 使用方法：在 PowerShell 中运行 .\install_gpu_env.ps1

$ErrorActionPreference = "Stop"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  琪亚娜 AI - GPU 环境安装脚本" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# 切换到项目目录
Set-Location "G:\123\AIChat\Kiana"

# 步骤 1: 创建虚拟环境
Write-Host "[1/5] 创建 Python 3.10 虚拟环境..." -ForegroundColor Yellow
try {
    & py -3.10 -m venv venv_gpu
} catch {
    Write-Host "错误：创建虚拟环境失败" -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
    exit 1
}
Write-Host "[OK] 虚拟环境创建成功" -ForegroundColor Green
Write-Host ""

# 步骤 2: 激活虚拟环境
Write-Host "[2/5] 激活虚拟环境..." -ForegroundColor Yellow
try {
    & .\venv_gpu\Scripts\Activate.ps1
} catch {
    Write-Host "错误：激活虚拟环境失败" -ForegroundColor Red
    Write-Host "提示：运行 Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser" -ForegroundColor Yellow
    Write-Host $_.Exception.Message -ForegroundColor Red
    exit 1
}
Write-Host "[OK] 虚拟环境已激活" -ForegroundColor Green
Write-Host ""

# 步骤 3: 升级 pip
Write-Host "[3/5] 升级 pip..." -ForegroundColor Yellow
try {
    & python -m pip install --upgrade pip
} catch {
    Write-Host "错误：升级 pip 失败" -ForegroundColor Red
    exit 1
}
Write-Host "[OK] pip 升级完成" -ForegroundColor Green
Write-Host ""

# 步骤 4: 安装 PyTorch（GPU 版本）
Write-Host "[4/5] 安装 PyTorch 2.5.1+cu124 (支持 RTX 5050)..." -ForegroundColor Yellow
Write-Host "提示：这可能需要 5-10 分钟，请耐心等待..." -ForegroundColor Cyan
try {
    & pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu124
} catch {
    Write-Host "错误：安装 PyTorch 失败" -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
    exit 1
}
Write-Host "[OK] PyTorch 安装成功" -ForegroundColor Green
Write-Host ""

# 步骤 5: 安装其他依赖
Write-Host "[5/5] 安装其他依赖包..." -ForegroundColor Yellow
try {
    & pip install transformers peft accelerate bitsandbytes
} catch {
    Write-Host "错误：安装依赖失败" -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
    exit 1
}
Write-Host "[OK] 依赖包安装成功" -ForegroundColor Green
Write-Host ""

# 验证安装
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  验证安装" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
try {
    & python -c "import torch; print('CUDA 可用:', torch.cuda.is_available()); print('GPU 设备:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU')"
} catch {
    Write-Host "警告：验证失败" -ForegroundColor Yellow
}
Write-Host ""

# 完成
Write-Host "========================================" -ForegroundColor Green
Write-Host "  安装完成!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "下一步操作:" -ForegroundColor Cyan
Write-Host "1. 激活环境：.\venv_gpu\Scripts\Activate.ps1" -ForegroundColor White
Write-Host "2. 运行测试：python scripts/test_kiana_model.py" -ForegroundColor White
Write-Host ""
Write-Host "提示：每次使用前需要激活虚拟环境" -ForegroundColor Yellow
