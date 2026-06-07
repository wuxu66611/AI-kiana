let currentCharacterId = 'kiana';
let currentSessionId = generateSessionId();
let isSending = false;
let voiceEnabled = true;
let isRecording = false;
let recognition = null;
let currentAudioBlob = null;

document.addEventListener('DOMContentLoaded', () => {
    loadCharacter();
    loadSessions();
    setupInput();
    initSpeechRecognition();
});

function generateSessionId() {
    return 'session_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
}

function setupInput() {
    const input = document.getElementById('messageInput');
    input.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });
    input.addEventListener('input', function() {
        this.style.height = 'auto';
        this.style.height = Math.min(this.scrollHeight, 120) + 'px';
    });
}

function initSpeechRecognition() {
    if ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window) {
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        recognition = new SpeechRecognition();
        recognition.lang = 'zh-CN';
        recognition.continuous = false;
        recognition.interimResults = true;
        recognition.onresult = (event) => {
            let finalTranscript = '';
            let interimTranscript = '';
            for (let i = event.resultIndex; i < event.results.length; i++) {
                const transcript = event.results[i][0].transcript;
                if (event.results[i].isFinal) {
                    finalTranscript += transcript;
                } else {
                    interimTranscript += transcript;
                }
            }
            const input = document.getElementById('messageInput');
            if (finalTranscript) {
                input.value += finalTranscript;
            } else if (interimTranscript) {
                input.value = input.value.replace(/\[识别中\].*$/, '') + interimTranscript + '[识别中]';
            }
        };
        recognition.onerror = (event) => {
            console.error('语音识别错误:', event.error);
            stopRecording();
        };
        recognition.onend = () => {
            stopRecording();
        };
    } else {
        document.getElementById('voiceInputBtn').title = '浏览器不支持语音识别';
    }
}

function startVoiceInput() {
    if (!recognition) {
        alert('您的浏览器不支持语音识别功能');
        return;
    }
    if (isRecording) {
        recognition.stop();
        stopRecording();
    } else {
        recognition.start();
        isRecording = true;
        document.getElementById('voiceInputBtn').classList.add('recording');
        showVoiceStatus('正在聆听...');
    }
}

function stopRecording() {
    isRecording = false;
    document.getElementById('voiceInputBtn').classList.remove('recording');
    hideVoiceStatus();
    const input = document.getElementById('messageInput');
    input.value = input.value.replace(/\[识别中\]/g, '');
}

function showVoiceStatus(text) {
    let statusEl = document.querySelector('.voice-status');
    if (!statusEl) {
        statusEl = document.createElement('div');
        statusEl.className = 'voice-status';
        document.body.appendChild(statusEl);
    }
    statusEl.textContent = text;
    statusEl.classList.add('active');
}

function hideVoiceStatus() {
    const statusEl = document.querySelector('.voice-status');
    if (statusEl) statusEl.classList.remove('active');
}

async function loadCharacter() {
    try {
        const response = await fetch(`/api/characters/${currentCharacterId}`);
        const result = await response.json();
        if (result.success) {
            const char = result.data;
            document.getElementById('characterName').textContent = char.display_name || char.name;
            document.getElementById('greetingText').textContent = char.greeting_message || '你好！';
            document.getElementById('chatAvatar').querySelector('.avatar-text').textContent = char.name.charAt(0);
            document.querySelector('.welcome-avatar').textContent = char.name.charAt(0);
        }
    } catch (error) {
        console.error('加载角色失败:', error);
    }
}

async function loadSessions() {
    try {
        const response = await fetch(`/api/history/${currentCharacterId}/sessions`);
        const result = await response.json();
        const listEl = document.getElementById('sessionList');
        listEl.innerHTML = '';
        if (result.data && result.data.length > 0) {
            result.data.forEach(session => {
                const item = document.createElement('div');
                item.className = 'session-item';
                item.innerHTML = `
                    <div class="session-title">${session.last_message || '新对话'}</div>
                    <div class="session-time">${formatTime(session.last_time)}</div>
                `;
                item.onclick = () => switchSession(session.session_id);
                listEl.appendChild(item);
            });
        } else {
            listEl.innerHTML = '<div class="session-item active">新对话</div>';
        }
    } catch (error) {
        console.error('加载会话列表失败:', error);
    }
}

function switchSession(sessionId) {
    currentSessionId = sessionId;
    loadMessages();
    loadSessions();
}

async function loadMessages() {
    const container = document.getElementById('messagesContainer');
    container.innerHTML = '';
    try {
        const response = await fetch(`/api/history/${currentCharacterId}/${currentSessionId}`);
        const result = await response.json();
        if (result.data && result.data.length > 0) {
            result.data.forEach(msg => {
                appendMessage(msg.role === 'user' ? 'user' : 'bot', msg.content, msg.timestamp);
            });
        } else {
            showWelcome();
        }
    } catch (error) {
        console.error('加载消息失败:', error);
        showWelcome();
    }
}

function showWelcome() {
    const container = document.getElementById('messagesContainer');
    container.innerHTML = `
        <div class="welcome-message" id="welcomeMessage">
            <div class="welcome-avatar">${currentCharacterId.charAt(0).toUpperCase()}</div>
            <div class="welcome-text">
                <h3>你好呀！</h3>
                <p id="greetingText">开始和我聊天吧♪</p>
            </div>
        </div>
    `;
}

function appendMessage(type, content, timestamp, addVoiceBtn = false) {
    const container = document.getElementById('messagesContainer');
    const messageEl = document.createElement('div');
    messageEl.className = `message ${type}`;
    const avatar = type === 'user' ? '你' : (currentCharacterId.charAt(0).toUpperCase());
    let voiceBtnHtml = '';
    if (addVoiceBtn && type === 'bot') {
        voiceBtnHtml = `<button class="btn-play-voice" onclick="playVoice(this, '${escapeHtml(content)}')">🔊 播放语音</button>`;
    }
    messageEl.innerHTML = `
        <div class="message-avatar">${avatar}</div>
        <div>
            <div class="message-bubble">${escapeHtml(content)}</div>
            <div class="message-actions">${voiceBtnHtml}</div>
            <div class="message-time">${timestamp ? formatTime(timestamp) : ''}</div>
        </div>
    `;
    container.appendChild(messageEl);
    container.scrollTop = container.scrollHeight;
}

function appendStreamingMessage(type, content) {
    const container = document.getElementById('messagesContainer');
    let messageEl = container.querySelector('.message.streaming');
    if (!messageEl) {
        messageEl = document.createElement('div');
        messageEl.className = `message ${type} streaming`;
        const avatar = type === 'user' ? '你' : (currentCharacterId.charAt(0).toUpperCase());
        messageEl.innerHTML = `
            <div class="message-avatar">${avatar}</div>
            <div>
                <div class="message-bubble"></div>
                <div class="message-actions"></div>
            </div>
        `;
        container.appendChild(messageEl);
    }
    const bubble = messageEl.querySelector('.message-bubble');
    bubble.textContent += content;
    container.scrollTop = container.scrollHeight;
    return messageEl;
}

function finishStreamingMessage(fullContent) {
    const container = document.getElementById('messagesContainer');
    const messageEl = container.querySelector('.message.streaming');
    if (messageEl) {
        messageEl.classList.remove('streaming');
        const actionsEl = messageEl.querySelector('.message-actions');
        if (voiceEnabled) {
            actionsEl.innerHTML = `<button class="btn-play-voice" onclick="playVoice(this, '${escapeHtml(fullContent)}')">🔊 播放语音</button>`;
        }
        const timeEl = document.createElement('div');
        timeEl.className = 'message-time';
        timeEl.textContent = formatTime(new Date().toISOString());
        messageEl.querySelector('div:last-child').appendChild(timeEl);
    }
}

async function sendMessage() {
    const input = document.getElementById('messageInput');
    const message = input.value.trim();
    if (!message || isSending) return;
    isSending = true;
    document.getElementById('sendBtn').disabled = true;
    input.value = '';
    input.style.height = 'auto';
    const welcome = document.getElementById('welcomeMessage');
    if (welcome) welcome.remove();
    appendMessage('user', message);
    const botMessageEl = appendStreamingMessage('bot', '');
    let fullContent = '';
    try {
        const response = await fetch(`/api/chat/${currentCharacterId}/${currentSessionId}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: message })
        });
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        while (true) {
            const { done, value } = await reader.read();
            if (done) break;
            const chunk = decoder.decode(value, { stream: true });
            fullContent += chunk;
            appendStreamingMessage('bot', chunk);
        }
        finishStreamingMessage(fullContent);
        if (voiceEnabled && fullContent) {
            await playVoiceAuto(fullContent);
        }
        await loadSessions();
    } catch (error) {
        console.error('发送消息失败:', error);
        appendMessage('bot', '[错误] 发送消息失败，请检查网络连接');
    } finally {
        isSending = false;
        document.getElementById('sendBtn').disabled = false;
    }
}

async function playVoice(button, text) {
    if (button) {
        button.disabled = true;
        button.textContent = '🔊 播放中...';
    }
    try {
        const response = await fetch('/api/tts', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ text: text })
        });
        const result = await response.json();
        if (result.success) {
            const audioPlayer = document.getElementById('audioPlayer');
            audioPlayer.src = 'data:audio/mp3;base64,' + result.data.audio;
            audioPlayer.play();
            audioPlayer.onended = () => {
                if (button) {
                    button.disabled = false;
                    button.textContent = '🔊 重新播放';
                }
            };
        } else {
            throw new Error('TTS失败');
        }
    } catch (error) {
        console.error('播放语音失败:', error);
        if (button) {
            button.disabled = false;
            button.textContent = '🔊 播放失败';
        }
    }
}

async function playVoiceAuto(text) {
    const audioPlayer = document.getElementById('audioPlayer');
    if (audioPlayer.paused || audioPlayer.ended) {
        try {
            const response = await fetch('/api/tts', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ text: text })
            });
            const result = await response.json();
            if (result.success) {
                audioPlayer.src = 'data:audio/mp3;base64,' + result.data.audio;
                await audioPlayer.play();
            }
        } catch (error) {
            console.error('自动播放语音失败:', error);
        }
    }
}

function toggleVoice() {
    voiceEnabled = !voiceEnabled;
    const btn = document.getElementById('voiceBtn');
    if (voiceEnabled) {
        btn.textContent = '🔊';
        btn.classList.add('active');
    } else {
        btn.textContent = '🔇';
        btn.classList.remove('active');
        const audioPlayer = document.getElementById('audioPlayer');
        audioPlayer.pause();
    }
}

function createNewSession() {
    currentSessionId = generateSessionId();
    loadMessages();
    loadSessions();
}

async function clearCurrentSession() {
    if (!confirm('确定要清空当前对话吗？')) return;
    try {
        await fetch(`/api/history/${currentCharacterId}/${currentSessionId}`, {
            method: 'DELETE'
        });
        loadMessages();
    } catch (error) {
        console.error('清空对话失败:', error);
    }
}

async function cloneCurrentCharacter() {
    const newName = prompt('请输入新角色名称:');
    if (!newName) return;
    try {
        const response = await fetch(`/api/characters/${currentCharacterId}/clone`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name: newName })
        });
        const result = await response.json();
        if (result.success) {
            alert(`克隆成功！新角色ID: ${result.data.id}`);
            showCharacterPanel();
        } else {
            alert('克隆失败');
        }
    } catch (error) {
        console.error('克隆角色失败:', error);
        alert('克隆失败');
    }
}

async function showCharacterPanel() {
    const modal = document.getElementById('characterModal');
    modal.classList.add('active');
    const listEl = document.getElementById('characterList');
    listEl.innerHTML = '<p>加载中...</p>';
    try {
        const response = await fetch('/api/characters');
        const result = await response.json();
        listEl.innerHTML = '';
        if (result.data) {
            result.data.forEach(char => {
                const item = document.createElement('div');
                item.className = 'character-item';
                item.innerHTML = `
                    <div class="char-info">
                        <h4>${char.display_name || char.name}</h4>
                        <p>${char.description || ''}</p>
                    </div>
                    <div class="char-actions">
                        <button class="btn-select" onclick="selectCharacter('${char.id}')">选择</button>
                    </div>
                `;
                listEl.appendChild(item);
            });
        }
    } catch (error) {
        console.error('加载角色列表失败:', error);
        listEl.innerHTML = '<p>加载失败</p>';
    }
}

function closeCharacterPanel() {
    document.getElementById('characterModal').classList.remove('active');
}

function selectCharacter(charId) {
    currentCharacterId = charId;
    currentSessionId = generateSessionId();
    closeCharacterPanel();
    loadCharacter();
    loadMessages();
    loadSessions();
}

async function exportTrainingData() {
    if (!confirm('确定要导出训练数据吗？')) return;
    try {
        const response = await fetch(`/api/training/${currentCharacterId}/export`, {
            method: 'POST'
        });
        const result = await response.json();
        if (result.success) {
            alert(`导出成功！共 ${result.data.count} 条训练数据\n文件位置: ${result.data.file}`);
        } else {
            alert('导出失败');
        }
    } catch (error) {
        console.error('导出数据失败:', error);
        alert('导出失败');
    }
}

function escapeHtml(text) {
    return text.replace(/'/g, "\\'").replace(/"/g, '\\"').replace(/\n/g, ' ');
}

function formatTime(timestamp) {
    if (!timestamp) return '';
    const date = new Date(timestamp);
    const now = new Date();
    const diff = now - date;
    if (diff < 60000) return '刚刚';
    if (diff < 3600000) return `${Math.floor(diff / 60000)}分钟前`;
    if (diff < 86400000) return `${Math.floor(diff / 3600000)}小时前`;
    return date.toLocaleDateString('zh-CN');
}
