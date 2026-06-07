@echo off
chcp 65001 >nul
echo ========================================
echo   琪亚娜 AI 聊天机器人 - 启动脚本
echo ========================================
echo.
echo [1/2] 正在启动后端服务...
echo.

start http://localhost:8000/floating

python main.py

echo.
echo ========================================
echo   服务已停止
echo ========================================
pause
