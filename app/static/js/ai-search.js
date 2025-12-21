// AI搜索交互逻辑
(function() {
    const chatMessages = document.getElementById('chatMessages');
    const chatInput = document.getElementById('chatInput');
    const sendButton = document.getElementById('sendButton');
    const clearChatBtn = document.getElementById('clearChatBtn');
    
    // 对话历史
    let conversationHistory = [];
    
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
    
    // 发送消息
    async function sendMessage() {
        const query = chatInput.value.trim();
        if (!query) return;
        
        // 禁用输入
        chatInput.disabled = true;
        sendButton.disabled = true;
        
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
            // 调用API
            const response = await fetch('/api/ai/search', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    query: query,
                    history: conversationHistory
                })
            });
            
            const data = await response.json();
            
            // 移除加载消息
            removeMessage(loadingId);
            
            if (data.success) {
                // 添加AI回答
                addMessage('ai', data.answer, false, data.sources, data.documents);
                
                // 更新对话历史
                conversationHistory.push({
                    role: 'assistant',
                    content: data.answer
                });
            } else {
                // 显示错误消息
                addMessage('ai', '抱歉，发生了错误：' + (data.error || '未知错误'), false);
            }
        } catch (error) {
            // 移除加载消息
            removeMessage(loadingId);
            addMessage('ai', '抱歉，网络错误，请稍后重试。', false);
            console.error('AI搜索错误:', error);
        } finally {
            // 恢复输入
            chatInput.disabled = false;
            chatInput.focus();
        }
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
    clearChatBtn.addEventListener('click', clearChat);
    
    // 初始化：聚焦输入框
    chatInput.focus();
})();

