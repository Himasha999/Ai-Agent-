/**
 * Ask AI Chat Studio - Client Logic
 */

document.addEventListener('DOMContentLoaded', () => {
    let currentSessionId = null;
    let isGenerating = false;

    const sessionsListEl = document.getElementById('sessions-list');
    const messagesListEl = document.getElementById('messages-list');
    const welcomeScreenEl = document.getElementById('welcome-screen');
    const promptInputEl = document.getElementById('prompt-input');
    const btnSendEl = document.getElementById('btn-send-prompt');
    const btnNewChatEl = document.getElementById('btn-new-chat');
    const btnClearChatEl = document.getElementById('btn-clear-chat');
    const typingIndicatorEl = document.getElementById('typing-indicator');
    const currentChatTitleEl = document.getElementById('current-chat-title');
    const personaSelectEl = document.getElementById('ai-persona-select');
    const chatContainerEl = document.getElementById('chat-messages-container');

    // Setup marked options for markdown rendering
    if (window.marked) {
        marked.setOptions({
            breaks: true,
            gfm: true,
        });
    }

    // Helper: JSONRPC Call
    async function jsonRpc(url, params = {}) {
        const response = await fetch(url, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                jsonrpc: '2.0',
                method: 'call',
                params: params,
                id: Math.floor(Math.random() * 100000),
            })
        });
        const data = await response.json();
        return data.result || data;
    }

    // Scroll chat to bottom
    function scrollToBottom() {
        if (chatContainerEl) {
            chatContainerEl.scrollTop = chatContainerEl.scrollHeight;
        }
    }

    // Load Sessions list
    async function loadSessions() {
        try {
            const res = await jsonRpc('/ai-agent/api/sessions');
            if (res && res.status === 'success') {
                renderSessions(res.sessions);
            }
        } catch (e) {
            console.error("Failed to load sessions", e);
        }
    }

    // Render Sessions in Sidebar
    function renderSessions(sessions) {
        if (!sessionsListEl) return;
        sessionsListEl.innerHTML = '';

        if (sessions.length === 0) {
            sessionsListEl.innerHTML = '<div class="text-white-50 small p-2">No past chats yet.</div>';
            return;
        }

        sessions.forEach(s => {
            const item = document.createElement('div');
            item.className = `session-item ${currentSessionId === s.id ? 'active' : ''}`;
            item.dataset.id = s.id;
            item.innerHTML = `
                <div class="d-flex align-items-center gap-2 overflow-hidden flex-grow-1">
                    <i class="fa fa-comment-o text-white-50"></i>
                    <span class="text-truncate">${s.name || 'Chat'}</span>
                </div>
                <button class="btn btn-sm text-danger session-delete-btn p-0 ms-1" data-id="${s.id}" title="Delete">
                    <i class="fa fa-trash-o"></i>
                </button>
            `;

            item.addEventListener('click', (e) => {
                if (!e.target.closest('.session-delete-btn')) {
                    selectSession(s.id, s.name);
                }
            });

            const delBtn = item.querySelector('.session-delete-btn');
            if (delBtn) {
                delBtn.addEventListener('click', async (e) => {
                    e.stopPropagation();
                    if (confirm('Delete this conversation?')) {
                        await jsonRpc(`/ai-agent/api/session/${s.id}/delete`);
                        if (currentSessionId === s.id) {
                            startNewChat();
                        }
                        loadSessions();
                    }
                });
            }

            sessionsListEl.appendChild(item);
        });
    }

    // Select and load a session
    async function selectSession(sessionId, title) {
        currentSessionId = sessionId;
        if (currentChatTitleEl) currentChatTitleEl.textContent = title || 'Conversation';

        document.querySelectorAll('.session-item').forEach(el => {
            el.classList.toggle('active', parseInt(el.dataset.id) === sessionId);
        });

        try {
            const res = await jsonRpc(`/ai-agent/api/session/${sessionId}/messages`);
            if (res && res.status === 'success') {
                renderMessages(res.messages);
            }
        } catch (e) {
            console.error("Failed to load messages", e);
        }
    }

    // Render Messages inside Chat Area
    function renderMessages(messages) {
        if (!messagesListEl) return;
        messagesListEl.innerHTML = '';

        if (messages.length === 0) {
            if (welcomeScreenEl) welcomeScreenEl.classList.remove('d-none');
            return;
        }

        if (welcomeScreenEl) welcomeScreenEl.classList.add('d-none');

        messages.forEach(m => {
            appendMessageBubble(m.sender_type, m.content, m.created_at, false);
        });

        scrollToBottom();
    }

    // Append single message bubble
    function appendMessageBubble(senderType, content, timestamp, shouldScroll = true) {
        if (welcomeScreenEl) welcomeScreenEl.classList.add('d-none');

        const isUser = senderType === 'user';
        const bubble = document.createElement('div');
        bubble.className = `message-bubble ${isUser ? 'message-user' : 'message-ai'}`;

        const avatar = isUser
            ? `<div class="avatar-icon avatar-user"><i class="fa fa-user"></i></div>`
            : `<div class="avatar-icon avatar-ai"><i class="fa fa-bolt"></i></div>`;

        let formattedContent = content;
        if (!isUser && window.marked) {
            try {
                formattedContent = marked.parse(content);
            } catch (e) {
                formattedContent = `<p>${content}</p>`;
            }
        } else if (isUser) {
            formattedContent = `<p style="margin:0; white-space: pre-wrap;">${content}</p>`;
        }

        bubble.innerHTML = `
            ${avatar}
            <div class="message-content flex-grow-1 overflow-hidden">
                <div class="d-flex justify-content-between align-items-center mb-1">
                    <span class="fw-bold small ${isUser ? 'text-info' : 'text-primary'}">${isUser ? 'You' : 'Odoo AI Copilot'}</span>
                    <span class="text-white-50 small" style="font-size: 0.72rem;">${timestamp || ''}</span>
                </div>
                <div class="markdown-body">${formattedContent}</div>
            </div>
        `;

        messagesListEl.appendChild(bubble);

        if (shouldScroll) {
            scrollToBottom();
        }
    }

    // Start New Chat
    function startNewChat() {
        currentSessionId = null;
        if (currentChatTitleEl) currentChatTitleEl.textContent = 'New Conversation';
        if (messagesListEl) messagesListEl.innerHTML = '';
        if (welcomeScreenEl) welcomeScreenEl.classList.remove('d-none');
        document.querySelectorAll('.session-item').forEach(el => el.classList.remove('active'));
        if (promptInputEl) promptInputEl.focus();
    }

    // Send Prompt Handler
    async function handleSendPrompt(customPrompt = null) {
        if (isGenerating) return;

        const text = customPrompt || (promptInputEl ? promptInputEl.value.trim() : '');
        if (!text) return;

        if (promptInputEl) {
            promptInputEl.value = '';
            promptInputEl.style.height = 'auto';
        }

        isGenerating = true;

        // Append user bubble
        appendMessageBubble('user', text, 'Just now');

        // Show typing indicator
        if (typingIndicatorEl) typingIndicatorEl.classList.remove('d-none');
        scrollToBottom();

        const persona = personaSelectEl ? personaSelectEl.value : 'general';

        try {
            const res = await jsonRpc('/ai-agent/api/ask', {
                prompt: text,
                session_id: currentSessionId,
                persona: persona,
            });

            if (typingIndicatorEl) typingIndicatorEl.classList.add('d-none');

            if (res && res.status === 'success') {
                currentSessionId = res.session_id;
                if (currentChatTitleEl) currentChatTitleEl.textContent = res.session_name;

                appendMessageBubble('assistant', res.message.content, 'Just now');
                loadSessions(); // refresh history title
            } else if (res && res.message) {
                appendMessageBubble('assistant', res.message.content, 'Just now');
            }
        } catch (e) {
            console.error("Ask AI Error", e);
            if (typingIndicatorEl) typingIndicatorEl.classList.add('d-none');
            appendMessageBubble('assistant', `⚠️ Failed to get AI response: ${e.message || 'Connection error'}`, 'Just now');
        } finally {
            isGenerating = false;
        }
    }

    // Event Listeners
    if (btnSendEl) {
        btnSendEl.addEventListener('click', () => handleSendPrompt());
    }

    if (promptInputEl) {
        promptInputEl.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                handleSendPrompt();
            }
        });

        // Auto-expand textarea
        promptInputEl.addEventListener('input', function() {
            this.style.height = 'auto';
            this.style.height = (this.scrollHeight) + 'px';
        });
    }

    if (btnNewChatEl) {
        btnNewChatEl.addEventListener('click', startNewChat);
    }

    if (btnClearChatEl) {
        btnClearChatEl.addEventListener('click', () => {
            if (confirm('Clear messages from this screen?')) {
                startNewChat();
            }
        });
    }

    // Suggestion Cards click
    document.querySelectorAll('.suggestion-card').forEach(card => {
        card.addEventListener('click', () => {
            const prompt = card.dataset.prompt;
            if (prompt) {
                handleSendPrompt(prompt);
            }
        });
    });

    // Initial Load
    loadSessions();
});
