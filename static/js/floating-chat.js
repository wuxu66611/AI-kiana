// 琪亚娜·卡斯兰娜 - 悬浮聊天框逻辑

const API_BASE = window.location.origin;
let sessionId = null;
let isGenerating = false;
let isVoiceRecording = false;
let recognition = null;
let isElectron = false;

// 初始化
document.addEventListener('DOMContentLoaded', () => {
    // 检测是否在 Electron 环境中
    isElectron = typeof window.electronAPI !== 'undefined';
    
    loadSession();
    initDraggable();
    initSpeechRecognition();
    
    // 如果在 Electron 中，监听窗口移动事件
    if (isElectron && window.electronAPI) {
        window.electronAPI.onWindowMoved((bounds) => {
            console.log('窗口移动到了:', bounds);
        });
    }
});

// ===== 聊天框控制 =====

function toggleChat() {
    const chatWindow = document.getElementById('chatWindow');
    const floatBtn = document.getElementById('floatBtn');
    
    if (chatWindow.classList.contains('active')) {
        chatWindow.classList.remove('active');
        floatBtn.classList.remove('hidden');
    } else {
        chatWindow.classList.add('active');
        floatBtn.classList.add('hidden');
        document.getElementById('messageInput').focus();
    }
}

function minimizeChat() {
    const chatWindow = document.getElementById('chatWindow');
    const floatBtn = document.getElementById('floatBtn');
    
    chatWindow.classList.remove('active');
    chatWindow.classList.add('minimized');
    floatBtn.classList.remove('hidden');
    
    // 在 Electron 中隐藏窗口
    if (isElectron && window.electronAPI) {
        window.electronAPI.minimizeWindow();
    }
}

function closeChat() {
    // 在 Electron 中隐藏到托盘
    if (isElectron && window.electronAPI) {
        window.electronAPI.closeWindow();
    } else {
        minimizeChat();
    }
}

// ===== 拖拽功能 =====

function initDraggable() {
    const titlebar = document.getElementById('chatTitlebar');
    const chatWindow = document.getElementById('chatWindow');
    
    let isDragging = false;
    let startX, startY, startLeft, startTop;
    
    titlebar.addEventListener('mousedown', (e) => {
        if (e.target.closest('.titlebar-actions')) return;
        
        isDragging = true;
        chatWindow.classList.add('dragging');
        
        const rect = chatWindow.getBoundingClientRect();
        startX = e.clientX;
        startY = e.clientY;
        startLeft = rect.left;
        startTop = rect.top;
        
        document.addEventListener('mousemove', onMouseMove);
        document.addEventListener('mouseup', onMouseUp);
    });
    
    function onMouseMove(e) {
        if (!isDragging) return;
        
        const dx = e.clientX - startX;
        const dy = e.clientY - startY;
        
        let newLeft = startLeft + dx;
        let newTop = startTop + dy;
        
        // 边界限制
        const windowWidth = window.innerWidth;
        const windowHeight = window.innerHeight;
        const chatRect = chatWindow.getBoundingClientRect();
        
        newLeft = Math.max(0, Math.min(newLeft, windowWidth - chatRect.width));
        newTop = Math.max(0, Math.min(newTop, windowHeight - chatRect.height));
        
        chatWindow.style.left = newLeft + 'px';
        chatWindow.style.top = newTop + 'px';
        chatWindow.style.right = 'auto';
        chatWindow.style.bottom = 'auto';
    }
    
    function onMouseUp() {
        isDragging = false;
        chatWindow.classList.remove('dragging');
        document.removeEventListener('mousemove', onMouseMove);
        document.removeEventListener('mouseup', onMouseUp);
    }
}

// ===== 会话管理 =====

async function loadSession() {
    try {
        const response = await fetch(`${API_BASE}/api/session/create`);
        const data = await response.json();
        sessionId = data.session_id;
    } catch (error) {
        console.error('创建会话失败:', error);
    }
}

// ===== 消息发送 =====

async function sendMessage() {
    const input = document.getElementById('messageInput');
    const message = input.value.trim();
    
    if (!message || isGenerating) return;
    
    input.value = '';
    addMessage('user', message);
    showTypingIndicator();
    isGenerating = true;
    
    try {
        const response = await fetch(`${API_BASE}/api/chat`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                message: message,
                session_id: sessionId
            })
        });
        
        removeTypingIndicator();
        
        if (response.ok) {
            const data = await response.json();
            addMessage('bot', data.reply);
        } else {
            addMessage('bot', '哎呀，出了点问题...请稍后再试！');
        }
    } catch (error) {
        removeTypingIndicator();
        addMessage('bot', '网络连接失败了...检查一下网络吧！');
    }
    
    isGenerating = false;
}

function handleKeyPress(event) {
    if (event.key === 'Enter' && !event.shiftKey) {
        event.preventDefault();
        sendMessage();
    }
}

// ===== 消息渲染 =====

function addMessage(role, content) {
    const container = document.getElementById('chatMessages');
    
    const msgDiv = document.createElement('div');
    msgDiv.className = `message ${role}`;
    
    const time = new Date().toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' });
    
    msgDiv.innerHTML = `
        <div class="msg-avatar">${role === 'user' ? 'U' : 'K'}</div>
        <div>
            <div class="msg-bubble">${escapeHtml(content)}</div>
            <div class="msg-time">${time}</div>
        </div>
    `;
    
    container.appendChild(msgDiv);
    container.scrollTop = container.scrollHeight;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function showTypingIndicator() {
    const container = document.getElementById('chatMessages');
    const typing = document.createElement('div');
    typing.className = 'typing-indicator';
    typing.id = 'typingIndicator';
    typing.innerHTML = '<span></span><span></span><span></span>';
    container.appendChild(typing);
    container.scrollTop = container.scrollHeight;
}

function removeTypingIndicator() {
    const indicator = document.getElementById('typingIndicator');
    if (indicator) indicator.remove();
}

// ===== 语音输入 =====

function initSpeechRecognition() {
    if ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window) {
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        recognition = new SpeechRecognition();
        recognition.lang = 'zh-CN';
        recognition.continuous = false;
        recognition.interimResults = false;
        
        recognition.onresult = (event) => {
            const transcript = event.results[0][0].transcript;
            document.getElementById('messageInput').value = transcript;
            stopVoiceRecording();
        };
        
        recognition.onerror = (event) => {
            console.error('语音识别错误:', event.error);
            stopVoiceRecording();
        };
        
        recognition.onend = () => {
            stopVoiceRecording();
        };
    }
}

function toggleVoiceInput() {
    if (!recognition) {
        alert('你的浏览器不支持语音识别功能');
        return;
    }
    
    if (isVoiceRecording) {
        recognition.stop();
        stopVoiceRecording();
    } else {
        recognition.start();
        startVoiceRecording();
    }
}

function startVoiceRecording() {
    isVoiceRecording = true;
    const btn = document.getElementById('voiceBtn');
    btn.classList.add('recording');
    document.getElementById('voiceIndicator').classList.add('active');
}

function stopVoiceRecording() {
    isVoiceRecording = false;
    const btn = document.getElementById('voiceBtn');
    btn.classList.remove('recording');
    document.getElementById('voiceIndicator').classList.remove('active');
}

// ===== 键盘快捷键 =====

document.addEventListener('keydown', (e) => {
    // Ctrl/Cmd + Shift + K 打开/关闭聊天框
    if ((e.ctrlKey || e.metaKey) && e.shiftKey && e.key === 'K') {
        e.preventDefault();
        toggleChat();
    }
    
    // Escape 最小化聊天框
    if (e.key === 'Escape') {
        const chatWindow = document.getElementById('chatWindow');
        if (chatWindow.classList.contains('active')) {
            minimizeChat();
        }
    }
});
