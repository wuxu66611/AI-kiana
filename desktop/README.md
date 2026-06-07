# Kiana AI Desktop - 桌面聊天助手

琪亚娜·卡斯兰娜 AI 聊天机器人的桌面端版本，基于 Electron 框架开发。

## 功能特性

- 无边框透明窗口设计
- 始终置顶，悬浮在桌面之上
- 支持拖拽移动到任意位置
- 最小化到系统托盘
- 双击托盘图标恢复窗口
- 完整的聊天功能（文字+语音）
- 自动启动后端服务

## 快速开始

### 开发模式运行

```bash
cd desktop
npm install
npm start
```

### 打包可执行文件

```bash
cd desktop
npx electron-packager . KianaAI --platform=win32 --arch=x64 --out=dist --overwrite --icon=assets/tray-icon.ico --prune=false --electronVersion=28.3.3
```

打包完成后，可执行文件在 `dist/KianaAI-win32-x64/` 目录下。

### 分发方式

打包后的 `dist/KianaAI-win32-x64/` 文件夹即为一个**免安装**的便携应用：

1. **直接运行**：双击 `Kiana AI.exe` 即可启动
2. **创建快捷方式**：右键 `Kiana AI.exe` → "发送到" → "桌面快捷方式"
3. **压缩分发**：将整个 `KianaAI-win32-x64` 文件夹压缩为 `.zip` 分发给用户

**注意**：用户电脑上需要安装 Python 环境才能运行（因为后端是 Python FastAPI 服务）。

## 文件结构

```
desktop/
├── main.js              # Electron 主进程
├── preload.js           # 预加载脚本
├── package.json         # 项目配置
├── create_icon.py       # 图标生成脚本
├── assets/              # 图标资源
│   ── tray-icon.ico    # 多尺寸托盘图标
└── README.md            # 说明文档

dist/
── KianaAI-win32-x64/   # 打包后的可执行文件目录
    ├── Kiana AI.exe     # 主程序
    └── resources/       # 后端资源文件
        └── backend/
            ├── main.py  # FastAPI 后端
            ├── characters/  # 角色配置
            ├── static/      # 前端页面
            └── ...
```

## 运行要求

- **Python 3.8+**（需要安装 Flask/FastAPI 等依赖）
- **网络连接**（调用 AI API）
- **Windows 10/11**

## 常见问题

**Q: 托盘图标不显示？**
A: 检查任务栏设置 → "选择哪些图标显示在任务栏上"，确保 Kiana AI 的开关已开启。

**Q: 聊天框打不开？**
A: 检查后端是否启动成功。双击托盘图标 → "重启后端服务"。

**Q: 语音输入不能用？**
A: 需要允许浏览器麦克风权限。首次使用时会弹出权限请求。
