// AI搜索交互逻辑
(function() {
    const chatMessages = document.getElementById('chatMessages');
    const chatInput = document.getElementById('chatInput');
    const sendButton = document.getElementById('sendButton');
    const stopButton = document.getElementById('stopButton');
    const clearChatBtn = document.getElementById('clearChatBtn');
    const apiKeyBtn = document.getElementById('apiKeyBtn');
    const apiKeyModal = document.getElementById('apiKeyModal');
    const apiKeyInput = document.getElementById('apiKeyInput');
    const apiKeyVisible = document.getElementById('apiKeyVisible');
    const closeApiKeyModal = document.getElementById('closeApiKeyModal');
    const saveApiKeyBtn = document.getElementById('saveApiKeyBtn');
    const clearApiKeyBtn = document.getElementById('clearApiKeyBtn');
    
    // 对话历史
    let conversationHistory = [];
    // 当前流式请求的控制器
    let currentStreamController = null;
    let isStreaming = false;
    
    // API Key 管理
    const API_KEY_STORAGE_KEY = 'deepseek_api_key';
    
    // 从本地存储加载API key
    function loadApiKey() {
        try {
            return localStorage.getItem(API_KEY_STORAGE_KEY) || '';
        } catch (e) {
            console.error('读取API key失败:', e);
            return '';
        }
    }
    
    // 保存API key到本地存储
    function saveApiKey(key) {
        try {
            if (key) {
                localStorage.setItem(API_KEY_STORAGE_KEY, key);
            } else {
                localStorage.removeItem(API_KEY_STORAGE_KEY);
            }
        } catch (e) {
            console.error('保存API key失败:', e);
        }
    }
    
    // 初始化：加载保存的API key到输入框
    const savedApiKey = loadApiKey();
    if (savedApiKey) {
        apiKeyInput.value = savedApiKey;
    }
    
    // API key显示/隐藏切换
    apiKeyVisible.addEventListener('change', function() {
        apiKeyInput.type = this.checked ? 'text' : 'password';
    });
    
    // 打开API key设置弹窗
    apiKeyBtn.addEventListener('click', function() {
        apiKeyModal.style.display = 'flex';
    });
    
    // 关闭弹窗
    function closeModal() {
        apiKeyModal.style.display = 'none';
    }
    
    closeApiKeyModal.addEventListener('click', closeModal);
    
    // 点击遮罩层关闭
    apiKeyModal.addEventListener('click', function(e) {
        if (e.target === apiKeyModal) {
            closeModal();
        }
    });
    
    // 保存API key
    saveApiKeyBtn.addEventListener('click', function() {
        const apiKey = apiKeyInput.value.trim();
        saveApiKey(apiKey);
        closeModal();
        // 显示保存成功提示
        const savedApiKeyBtn = document.createElement('span');
        savedApiKeyBtn.textContent = '✓ 已保存';
        savedApiKeyBtn.style.cssText = 'margin-left: 8px; color: #4caf50; font-size: 12px;';
        apiKeyBtn.appendChild(savedApiKeyBtn);
        setTimeout(() => {
            savedApiKeyBtn.remove();
        }, 2000);
    });
    
    // 清除API key
    clearApiKeyBtn.addEventListener('click', function() {
        if (confirm('确定要清除API密钥吗？')) {
            apiKeyInput.value = '';
            saveApiKey('');
            closeModal();
        }
    });
    
    // 自动调整输入框高度
    function adjustTextareaHeight() {
        chatInput.style.height = 'auto';
        chatInput.style.height = Math.min(chatInput.scrollHeight, 200) + 'px';
    }
    
    // 输入框变化时启用/禁用发送按钮
    chatInput.addEventListener('input', function() {
        const hasText = this.value.trim().length > 0;
        sendButton.disabled = !hasText;
        adjustTextareaHeight();
    });
    
    // 回车发送（Shift+Enter换行）
    chatInput.addEventListener('keydown', function(e) {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            if (!sendButton.disabled) {
                sendMessage();
            }
        }
    });
    
    // 发送消息（使用流式AI回答）
    async function sendMessage() {
        if (isStreaming) {
            // 正在回答时避免重复发送
            return;
        }

        const query = chatInput.value.trim();
        if (!query) return;
        
        // 禁用输入
        chatInput.disabled = true;
        sendButton.disabled = true;
        stopButton.disabled = false;
        
        // 添加用户消息
        addMessage('user', query);
        
        // 清空输入框
        chatInput.value = '';
        adjustTextareaHeight();
        
        // 更新对话历史
        conversationHistory.push({
            role: 'user',
            content: query
        });
        
        // 显示加载中的AI消息
        const loadingId = addMessage('ai', '', true);
        
        try {
            await streamAiAnswer(query, loadingId);
        } finally {
            // 结束流式状态
            isStreaming = false;
            currentStreamController = null;
            stopButton.disabled = true;

            // 恢复输入
            chatInput.disabled = false;
            chatInput.focus();
        }
    }

    // 使用流式接口获取AI回答，并逐步更新消息内容
    async function streamAiAnswer(query, loadingId) {
        const apiKey = loadApiKey();

        // 为本次流式请求创建 AbortController
        const controller = new AbortController();
        currentStreamController = controller;
        isStreaming = true;

        try {
            const response = await fetch('/api/ai/search/stream', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                signal: controller.signal,
                body: JSON.stringify({
                    query: query,
                    history: conversationHistory,
                    api_key: apiKey || undefined
                })
            });

            if (!response.ok || !response.body) {
                removeMessage(loadingId);
                addMessage('ai', '抱歉，服务器返回错误状态，请稍后重试。', false);
                return;
            }

            const reader = response.body.getReader();
            const decoder = new TextDecoder('utf-8');

            let done = false;
            let accumulated = '';

            // 第一次真正收到内容时，替换掉 loading 消息，创建一个新的 AI 消息容器
            let aiMessageId = null;
            let aiMessageDiv = null;
            let aiTextDiv = null;

            while (!done) {
                const { value, done: doneReading } = await reader.read();
                done = doneReading;
                if (value) {
                    const chunk = decoder.decode(value, { stream: true });
                    if (!chunk) continue;

                    if (!aiMessageDiv) {
                        // 第一个chunk到达：删除 loading，创建空消息容器
                        removeMessage(loadingId);
                        aiMessageId = addMessage('ai', '', false);
                        aiMessageDiv = document.getElementById(aiMessageId);
                        aiTextDiv = aiMessageDiv.querySelector('.message-text');
                    }

                    accumulated += chunk;
                    if (aiTextDiv) {
                        aiTextDiv.innerHTML = formatMessage(accumulated);
                        scrollToBottom();
                    }
                }
            }

            if (!accumulated) {
                // 如果什么都没收到，提示错误
                removeMessage(loadingId);
                addMessage('ai', '抱歉，没有收到AI的回答，请稍后重试。', false);
                return;
            }

            // 更新对话历史（基于完整回答）
            conversationHistory.push({
                role: 'assistant',
                content: accumulated
            });

            // 第二步：调用轻量文档接口，获取 documents，并附加到同一条 AI 消息下方
            try {
                const metaResp = await fetch('/api/ai/docs', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({
                        query: query,
                        top_k: 10
                    })
                });

                const metaData = await metaResp.json();
                if (metaResp.ok && metaData && metaData.success) {
                    const documents = metaData.documents || [];
                    const sources = documents.map(doc => doc.file_name || '').filter(Boolean);

                    if ((sources.length > 0 || documents.length > 0) && aiMessageDiv) {
                        appendSourcesAndDocuments(aiMessageDiv, sources, documents);
                        scrollToBottom();
                    }
                }
            } catch (e) {
                console.error('附加文档信息失败:', e);
            }
        } catch (error) {
            if (error.name === 'AbortError') {
                // 用户主动停止：静默处理，只保留已经生成的部分
                console.warn('AI 流式已被用户停止');
            } else {
                console.error('AI流式搜索错误:', error);
                removeMessage(loadingId);
                addMessage('ai', '抱歉，网络错误，请稍后重试。', false);
            }
        }
    }

    // 在现有 AI 消息元素下方追加 sources/documents 展示块
    function appendSourcesAndDocuments(aiMessageDiv, sources, documents) {
        const contentDiv = aiMessageDiv.querySelector('.message-content');
        if (!contentDiv) return;

        let sourcesHtml = '';
        if (sources && sources.length > 0) {
            sourcesHtml = `
                <div class="message-sources">
                    <div class="sources-title">📎 参考来源：</div>
                    <div class="sources-list">
                        ${sources.map((source, index) =>
                            `<div class="source-item">${index + 1}. ${escapeHtml(source)}</div>`
                        ).join('')}
                    </div>
                </div>
            `;
        }

        let documentsHtml = '';
        if (documents && documents.length > 0) {
            documentsHtml = `
                <div class="message-documents">
                    ${documents.map(doc => {
                        if (!doc.hdfs_path) return '';
                        const safePath = doc.hdfs_path.replace(/\//g, '|');
                        const previewUrl = `/preview/${encodeURIComponent(safePath)}`;
                        return `
                            <div class="document-item">
                                <a href="${previewUrl}" target="_blank" class="document-link">
                                    📄 ${escapeHtml(doc.file_name)}
                                </a>
                            </div>
                        `;
                    }).filter(html => html).join('')}
                </div>
            `;
        }

        if (!sourcesHtml && !documentsHtml) return;

        const wrapper = document.createElement('div');
        wrapper.innerHTML = `${sourcesHtml}${documentsHtml}`;
        contentDiv.appendChild(wrapper);
    }
    
    // 添加消息到聊天区域
    function addMessage(role, content, isLoading = false, sources = [], documents = []) {
        const messageId = 'msg-' + Date.now() + '-' + Math.random().toString(36).substr(2, 9);
        const messageDiv = document.createElement('div');
        messageDiv.id = messageId;
        messageDiv.className = `message ${role}-message`;
        
        if (role === 'user') {
            messageDiv.innerHTML = `
                <div class="message-content">
                    <div class="message-text">${escapeHtml(content)}</div>
                </div>
            `;
        } else {
            // AI消息
            let sourcesHtml = '';
            if (sources && sources.length > 0) {
                sourcesHtml = `
                    <div class="message-sources">
                        <div class="sources-title">📎 参考来源：</div>
                        <div class="sources-list">
                            ${sources.map((source, index) => 
                                `<div class="source-item">${index + 1}. ${escapeHtml(source)}</div>`
                            ).join('')}
                        </div>
                    </div>
                `;
            }
            
            let documentsHtml = '';
            if (documents && documents.length > 0) {
                documentsHtml = `
                    <div class="message-documents">
                        ${documents.map(doc => {
                            if (!doc.hdfs_path) return '';
                            const safePath = doc.hdfs_path.replace(/\//g, '|');
                            const previewUrl = `/preview/${encodeURIComponent(safePath)}`;
                            return `
                                <div class="document-item">
                                    <a href="${previewUrl}" target="_blank" class="document-link">
                                        📄 ${escapeHtml(doc.file_name)}
                                    </a>
                                </div>
                            `;
                        }).filter(html => html).join('')}
                    </div>
                `;
            }
            
            const loadingHtml = isLoading ? '<div class="loading-dots"><span></span><span></span><span></span></div>' : '';
            const contentHtml = isLoading ? loadingHtml : `<div class="message-text">${formatMessage(content)}</div>`;
            
            messageDiv.innerHTML = `
                <div class="message-avatar">
                    <svg viewBox="0 0 24 24" fill="currentColor">
                        <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-2 15l-5-5 1.41-1.41L10 14.17l7.59-7.59L19 8l-9 9z"/>
                    </svg>
                </div>
                <div class="message-content">
                    ${contentHtml}
                    ${sourcesHtml}
                    ${documentsHtml}
                </div>
            `;
        }
        
        chatMessages.appendChild(messageDiv);
        scrollToBottom();
        
        return messageId;
    }
    
    // 移除消息
    function removeMessage(messageId) {
        const message = document.getElementById(messageId);
        if (message) {
            message.remove();
        }
    }
    
    // 格式化消息内容（支持换行、链接等）
    function formatMessage(text) {
        // 转义HTML
        let html = escapeHtml(text);
        // 将换行转换为<br>
        html = html.replace(/\n/g, '<br>');
        // 可以添加更多格式化逻辑，如链接识别等
        return html;
    }
    
    // HTML转义
    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
    
    // 滚动到底部
    function scrollToBottom() {
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }
    
    // 清除对话
    function clearChat() {
        if (confirm('确定要清除所有对话记录吗？')) {
            conversationHistory = [];
            // 保留欢迎消息
            const welcomeMsg = chatMessages.querySelector('.ai-message');
            chatMessages.innerHTML = '';
            if (welcomeMsg) {
                chatMessages.appendChild(welcomeMsg);
            }
            scrollToBottom();
        }
    }
    
    // 绑定事件
    sendButton.addEventListener('click', sendMessage);
    stopButton.addEventListener('click', function() {
        if (currentStreamController) {
            currentStreamController.abort();
        }
        stopButton.disabled = true;
        isStreaming = false;
    });
    clearChatBtn.addEventListener('click', clearChat);
    
    // 初始化：聚焦输入框
    chatInput.focus();
})();

