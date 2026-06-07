@echo off
chcp 65001 >nul
echo ========================================
echo   琪亚娜 AI 桌面聊天助手 - 开发模式
echo ========================================
echo.
echo 提示：开发模式不需要重新打包，可以直接测试修改后的代码
echo.

cd desktop

echo [1/2] 检查 Electron 依赖...
if not exist "node_modules" (
    echo 正在安装依赖...
    npm install
)

echo.
echo [2/2] 启动 Electron 应用...
echo.

npm start

echo.
echo ========================================
echo   应用已关闭
echo ========================================
pause
