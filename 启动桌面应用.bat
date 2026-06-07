@echo off
chcp 65001 >nul
echo ========================================
echo   琪亚娜 AI 桌面聊天助手
echo ========================================
echo.
echo [正在启动] 正在打开琪亚娜桌面应用...
echo.

start "" "G:\123\AIChat\Kiana\desktop\dist\win-unpacked\琪亚娜 AI 聊天助手.exe"

echo [完成] 桌面应用已启动！
echo.
echo 提示：
echo - 聊天框会显示在桌面右下角
echo - 系统托盘有快捷菜单
echo - 快捷键：Ctrl+Shift+K 显示/隐藏聊天框
echo.
echo ========================================
timeout /t 3 /nobreak >nul
