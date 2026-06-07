@echo off
echo ========================================
echo   Kiana AI - GPU Environment Setup
echo ========================================
echo.

cd /d G:\123\AIChat\Kiana

echo [1/5] Creating Python 3.10 virtual environment...
py -3.10 -m venv venv_gpu
if errorlevel 1 (
    echo ERROR: Failed to create virtual environment
    pause
    exit /b 1
)
echo [OK] Virtual environment created
echo.

echo [2/5] Activating virtual environment...
call venv_gpu\Scripts\activate.bat
echo [OK] Environment activated
echo.

echo [3/5] Upgrading pip...
python -m pip install --upgrade pip
echo [OK] pip upgraded
echo.

echo [4/5] Installing PyTorch with CUDA support...
echo This may take 5-10 minutes, please be patient...
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu124
if errorlevel 1 (
    echo ERROR: Failed to install PyTorch
    pause
    exit /b 1
)
echo [OK] PyTorch installed
echo.

echo [5/5] Installing other dependencies...
pip install transformers peft accelerate bitsandbytes
if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)
echo [OK] Dependencies installed
echo.

echo ========================================
echo   Verifying Installation
echo ========================================
python -c "import torch; print('CUDA Available:', torch.cuda.is_available()); print('GPU Device:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU')"
echo.

echo ========================================
echo   Installation Complete!
echo ========================================
echo.
echo Next steps:
echo 1. Activate environment: .\venv_gpu\Scripts\Activate.ps1
echo 2. Run test: python scripts\test_kiana_model.py
echo.
pause
