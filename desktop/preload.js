// 预加载脚本 - 在渲染进程和主进程之间建立安全通信
const { contextBridge, ipcRenderer } = require('electron')

contextBridge.exposeInMainWorld('electronAPI', {
    // 最小化窗口
    minimizeWindow: () => ipcRenderer.send('minimize-window'),
    
    // 关闭窗口（隐藏到托盘）
    closeWindow: () => ipcRenderer.send('close-window'),
    
    // 获取窗口位置
    getWindowPosition: () => ipcRenderer.sendSync('get-window-position'),
    
    // 监听窗口移动事件
    onWindowMoved: (callback) => ipcRenderer.on('window-moved', (event, bounds) => callback(bounds))
})
