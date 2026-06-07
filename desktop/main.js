const { app, BrowserWindow, Tray, Menu, ipcMain, screen, shell } = require('electron')
const path = require('path')
const { spawn } = require('child_process')
const fs = require('fs')
const os = require('os')

let mainWindow = null
let tray = null
let backendProcess = null
let backendStatus = 'stopped' // stopped | starting | running | stopping | error
let backendGeneration = 0 // 进程生成号，防止旧进程事件干扰
let logBuffer = []
const MAX_LOG_LINES = 500

// ─── Windows 终端 UTF-8 修复 ────────────────────────────────────────
if (process.platform === 'win32') {
  try {
    const { execSync } = require('child_process')
    execSync('chcp 65001', { stdio: 'ignore' })
  } catch (_) { /* ignore */ }
}

// ─── 结构化日志系统 ────────────────────────────────────────────────
function sendLog(type, message) {
    const timestamp = new Date().toLocaleTimeString('zh-CN', { hour12: false })
    const logEntry = { type, message, timestamp }
    logBuffer.push(logEntry)
    if (logBuffer.length > MAX_LOG_LINES) {
        logBuffer = logBuffer.slice(-MAX_LOG_LINES)
    }
    if (mainWindow && !mainWindow.isDestroyed()) {
        mainWindow.webContents.send('backend-log', logEntry)
    }
    // 同时输出到控制台（带 UTF-8 支持）
    if (type === 'error') {
        console.error(`[${timestamp}] [ERROR] ${message}`)
    } else if (type === 'warn') {
        console.warn(`[${timestamp}] [WARN] ${message}`)
    } else {
        console.log(`[${timestamp}] [${type.toUpperCase()}] ${message}`)
    }
}

function updateBackendStatus(status, detail = '') {
    backendStatus = status
    if (mainWindow && !mainWindow.isDestroyed()) {
        mainWindow.webContents.send('backend-status-changed', { status, detail })
    }
}

// ── 优雅关闭进程 ──────────────────────────────────────────────────
function killProcessGracefully(proc, timeout = 5000) {
    return new Promise((resolve) => {
        if (!proc || proc.killed || proc.exitCode !== null) {
            resolve()
            return
        }
        
        let resolved = false
        const done = () => {
            if (!resolved) {
                resolved = true
                resolve()
            }
        }
        
        proc.on('close', done)
        
        // 发送 SIGTERM 优雅关闭
        proc.kill('SIGTERM')
        
        // 超时强杀
        setTimeout(() => {
            if (!resolved) {
                try { proc.kill('SIGKILL') } catch (e) { /* ignore */ }
                setTimeout(done, 500)
            }
        }, timeout)
    })
}

// ─── 启动后端 ──────────────────────────────────────────────────────
function startBackend() {
    if (backendProcess) {
        sendLog('warn', ' 后端服务已在运行中')
        return
    }
    
    const backendDir = getBackendPath()
    const backendPath = path.join(backendDir, 'main.py')
    
    if (!fs.existsSync(backendPath)) {
        sendLog('error', `✗ 未找到 main.py: ${backendPath}`)
        updateBackendStatus('error', '未找到 main.py')
        return
    }
    
    const pythonPath = process.platform === 'win32' ? 'python' : 'python3'
    const currentGeneration = ++backendGeneration
    
    updateBackendStatus('starting')
    sendLog('info', '◉ 正在启动琪亚娜后端服务...')
    sendLog('info', `  启动路径: ${backendPath}`)
    
    try {
        backendProcess = spawn(pythonPath, [backendPath], {
            cwd: backendDir,
            detached: false,
            env: {
                ...process.env,
                PYTHONIOENCODING: 'utf-8',
                PYTHONUNBUFFERED: '1'
            }
        })
        
        sendLog('info', `  进程 PID: ${backendProcess.pid}`)
        
        backendProcess.stdout.on('data', (data) => {
            if (backendGeneration !== currentGeneration) return
            const lines = new TextDecoder('utf-8').decode(data).split('\n')
            lines.forEach(line => {
                if (line.trim()) {
                    sendLog('stdout', line)
                }
                // 检测到启动成功
                if (backendStatus === 'starting' && line.includes('Uvicorn running')) {
                    updateBackendStatus('running')
                    sendLog('success', '✓ 琪亚娜后端服务已启动')
                }
            })
        })
        
        backendProcess.stderr.on('data', (data) => {
            if (backendGeneration !== currentGeneration) return
            const lines = new TextDecoder('utf-8').decode(data).split('\n')
            lines.forEach(line => {
                if (line.trim()) {
                    sendLog('stderr', line)
                }
            })
        })
        
        backendProcess.on('close', (code) => {
            if (backendGeneration !== currentGeneration) {
                console.log('[Main] 忽略旧后端进程 close 事件 (gen:', backendGeneration, '!= ', currentGeneration, ')')
                return
            }
            sendLog('info', `◉ 后端进程已退出 (code: ${code})`)
            backendProcess = null
            
            if (backendStatus === 'stopping') {
                updateBackendStatus('stopped')
                sendLog('info', '◉ 后端服务已停止')
            } else if (backendStatus === 'restarting') {
                sendLog('info', '◉ 等待重启流程...')
            } else {
                updateBackendStatus(code === 0 ? 'stopped' : 'error', `退出码: ${code}`)
                if (code !== 0) {
                    sendLog('error', '✗ 后端异常退出')
                }
            }
        })
        
        backendProcess.on('error', (err) => {
            if (backendGeneration !== currentGeneration) return
            sendLog('error', `✗ 启动失败: ${err.message}`)
            backendProcess = null
            updateBackendStatus('error', err.message)
        })
        
        // 延迟检测：3秒后进程还在就认为启动成功
        setTimeout(() => {
            if (backendProcess && !backendProcess.killed && backendStatus === 'starting') {
                updateBackendStatus('running')
                sendLog('success', '✓ 后端服务正在运行')
            }
        }, 3000)
        
    } catch (err) {
        sendLog('error', `✗ 启动失败: ${err.message}`)
        backendProcess = null
        updateBackendStatus('error', err.message)
    }
}

// ─── 停止后端 ──────────────────────────────────────────────────────
async function stopBackend() {
    if (!backendProcess) {
        sendLog('warn', '⚠ 后端服务未在运行')
        return
    }
    
    updateBackendStatus('stopping')
    sendLog('info', '◉ 正在停止后端服务...')
    
    try {
        await killProcessGracefully(backendProcess)
        backendProcess = null
        updateBackendStatus('stopped')
        sendLog('info', '◉ 后端服务已停止')
    } catch (err) {
        sendLog('error', `✗ 停止失败: ${err.message}`)
        backendProcess = null
        updateBackendStatus('stopped')
    }
}

// ─── 重启后端 ──────────────────────────────────────────────────────
async function restartBackend() {
    sendLog('info', '◉ 正在重启后端服务...')
    
    if (backendProcess) {
        updateBackendStatus('restarting')
        await stopBackend()
        await new Promise(resolve => setTimeout(resolve, 1000))
    }
    
    startBackend()
}

function getBackendPath() {
    if (app.isPackaged) {
        return path.join(process.resourcesPath, 'backend')
    } else {
        return path.join(__dirname, '..')
    }
}

// ─── 系统资源监控 ──────────────────────────────────────────────────
let _prevCpuInfo = null

function _getCpuTimes() {
    const cpus = os.cpus()
    let totalIdle = 0, totalTick = 0
    for (const cpu of cpus) {
        for (const type in cpu.times) totalTick += cpu.times[type]
        totalIdle += cpu.times.idle
    }
    return { idle: totalIdle / cpus.length, total: totalTick / cpus.length }
}

function getResourceUsage() {
    const totalMem = os.totalmem()
    const freeMem = os.freemem()
    const usedMem = totalMem - freeMem
    const memPercent = Math.round((usedMem / totalMem) * 100)
    
    const cur = _getCpuTimes()
    let cpuPercent = 0
    if (_prevCpuInfo) {
        const idleDiff = cur.idle - _prevCpuInfo.idle
        const totalDiff = cur.total - _prevCpuInfo.total
        cpuPercent = totalDiff > 0 ? Math.round((1 - idleDiff / totalDiff) * 100) : 0
    }
    _prevCpuInfo = cur
    
    return {
        cpuPercent,
        memPercent,
        memUsedGB: +(usedMem / 1073741824).toFixed(1),
        memTotalGB: +(totalMem / 1073741824).toFixed(1),
    }
}

// ─── 窗口创建 ──────────────────────────────────────────────────────
function createMainWindow() {
    const { width, height } = screen.getPrimaryDisplay().workAreaSize
    
    const windowWidth = 400
    const windowHeight = 600
    
    const x = width - windowWidth - 24
    const y = height - windowHeight - 80
    
    mainWindow = new BrowserWindow({
        x: x,
        y: y,
        width: windowWidth,
        height: windowHeight,
        frame: false,
        transparent: true,
        resizable: false,
        movable: true,
        alwaysOnTop: true,
        skipTaskbar: false,
        show: true,  // 立即显示窗口，不等待 ready-to-show
        webPreferences: {
            preload: path.join(__dirname, 'preload.js'),
            nodeIntegration: false,
            contextIsolation: true,
            webSecurity: false
        }
    })
    
    mainWindow.loadURL('http://localhost:8000/floating')
    
    // 设置超时，如果页面加载失败则显示错误信息
    setTimeout(() => {
        if (mainWindow && !mainWindow.isDestroyed()) {
            const webContents = mainWindow.webContents
            if (webContents && !webContents.isDestroyed()) {
                const url = webContents.getURL()
                if (!url || url === 'about:blank') {
                    sendLog('error', '✗ 页面加载超时')
                }
            }
        }
    }, 10000)
    
    mainWindow.webContents.on('did-fail-load', (event, errorCode, errorDescription) => {
        sendLog('error', `✗ 页面加载失败: ${errorDescription}`)
        sendLog('warn', '  请确保后端服务已启动 (端口 8000)')
    })
    
    mainWindow.webContents.on('did-finish-load', () => {
        sendLog('success', '✓ 聊天框界面已加载')
    })
    
    mainWindow.on('close', (event) => {
        if (!app.isQuiting) {
            event.preventDefault()
            mainWindow.hide()
        }
    })
    
    mainWindow.on('move', () => {
        if (mainWindow && !mainWindow.isDestroyed()) {
            const bounds = mainWindow.getBounds()
            if (mainWindow.webContents && !mainWindow.webContents.isDestroyed()) {
                mainWindow.webContents.send('window-moved', bounds)
            }
        }
    })
}

// ── 托盘 ──────────────────────────────────────────────────────────
function createTray() {
    const iconPath = path.join(__dirname, 'assets', 'tray-icon.ico')
    tray = new Tray(iconPath)
    
    const contextMenu = Menu.buildFromTemplate([
        {
            label: '打开聊天框',
            click: () => {
                if (mainWindow) {
                    if (!mainWindow.isVisible()) {
                        mainWindow.show()
                    }
                    mainWindow.restore()
                    mainWindow.focus()
                }
            }
        },
        {
            label: '重启后端服务',
            click: () => {
                restartBackend()
            }
        },
        { type: 'separator' },
        {
            label: '退出',
            click: () => {
                app.isQuiting = true
                app.quit()
            }
        }
    ])
    
    tray.setToolTip('琪亚娜 AI 聊天助手')
    tray.setContextMenu(contextMenu)
    
    tray.on('double-click', () => {
        if (mainWindow) {
            if (!mainWindow.isVisible()) {
                mainWindow.show()
            }
            mainWindow.restore()
            mainWindow.focus()
        }
    })
}

// ─── 应用启动 ──────────────────────────────────────────────────────
app.whenReady().then(() => {
    startBackend()
    
    // 注册全局快捷键
    const { globalShortcut } = require('electron')
    globalShortcut.register('CommandOrControl+Shift+K', () => {
        if (mainWindow) {
            if (mainWindow.isVisible()) {
                mainWindow.hide()
            } else {
                mainWindow.show()
                mainWindow.restore()
                mainWindow.focus()
            }
        }
    })
    
    setTimeout(() => {
        createMainWindow()
        createTray()
    }, 3000)
})

// ─── IPC 通信 ──────────────────────────────────────────────────────
ipcMain.on('minimize-window', () => {
    if (mainWindow) mainWindow.hide()
})

ipcMain.on('close-window', () => {
    if (mainWindow) mainWindow.hide()
})

ipcMain.on('get-window-position', (event) => {
    if (mainWindow) {
        event.returnValue = mainWindow.getBounds()
    }
})

// 获取后端状态
ipcMain.handle('get-backend-status', () => {
    return { status: backendStatus }
})

// 获取日志缓冲区
ipcMain.handle('get-backend-logs', () => {
    return logBuffer
})

// 清空日志
ipcMain.handle('clear-backend-logs', () => {
    logBuffer = []
    return { success: true }
})

// 获取系统资源使用情况
ipcMain.handle('get-resource-usage', () => {
    return getResourceUsage()
})

// 重启后端
ipcMain.handle('restart-backend', async () => {
    await restartBackend()
    return { success: true }
})

// 停止后端
ipcMain.handle('stop-backend', async () => {
    await stopBackend()
    return { success: true }
})

// 打开项目文件夹
ipcMain.handle('open-project-folder', () => {
    const projectDir = getBackendPath()
    if (fs.existsSync(projectDir)) {
        shell.openPath(projectDir)
    }
})

app.on('window-all-closed', () => {
    if (process.platform !== 'darwin') {
        app.isQuiting = true
        app.quit()
    }
})

app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) {
        createMainWindow()
    }
})

app.on('before-quit', async () => {
    app.isQuiting = true
    if (backendProcess) {
        await killProcessGracefully(backendProcess, 3000)
    }
})
