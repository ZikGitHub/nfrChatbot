// ui.js
const messagesContainer = document.getElementById('messages-container');
const statsList = document.getElementById('stats-list');
const ingestStatus = document.getElementById('ingest-status');
const chatInput = document.getElementById('chat-input');
const sendBtn = document.querySelector('.send-btn');

export function appendUserMessage(text) {
    const msgDiv = document.createElement('div');
    msgDiv.className = 'message msg-user';
    msgDiv.innerHTML = `<div class="message-content">${escapeHTML(text)}</div>`;
    messagesContainer.appendChild(msgDiv);
    scrollToBottom();
}

export function appendBotMessage(text, sources = []) {
    const msgDiv = document.createElement('div');
    msgDiv.className = 'message msg-bot';
    
    // Very basic markdown handling (bold, newlines, code)
    let formattedText = escapeHTML(text)
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/\n/g, '<br>')
        .replace(/`(.*?)`/g, '<code>$1</code>');

    let html = `<div class="message-content markdown-body">${formattedText}</div>`;
    
    if (sources && sources.length > 0) {
        let sourcesHtml = '<div class="sources-container"><strong>Sources:</strong>';
        sources.forEach((s, idx) => {
            sourcesHtml += `<a href="${s.url}" target="_blank" class="source-item">[${idx + 1}] ${s.title || s.url}</a>`;
        });
        sourcesHtml += '</div>';
        
        // Append sources inside the bot message wrapper but outside content to keep it distinct
        html = `<div class="message-content markdown-body">${formattedText}${sourcesHtml}</div>`;
    }
    
    msgDiv.innerHTML = html;
    messagesContainer.appendChild(msgDiv);
    scrollToBottom();
}

export function showTypingIndicator() {
    const msgDiv = document.createElement('div');
    msgDiv.className = 'message msg-bot typing-msg';
    msgDiv.id = 'typing-indicator';
    msgDiv.innerHTML = `
        <div class="message-content" style="padding: 0.5rem 1rem;">
            <div class="typing-indicator">
                <div class="typing-dot"></div>
                <div class="typing-dot"></div>
                <div class="typing-dot"></div>
            </div>
        </div>
    `;
    messagesContainer.appendChild(msgDiv);
    scrollToBottom();
}

export function removeTypingIndicator() {
    const indicator = document.getElementById('typing-indicator');
    if (indicator) {
        indicator.remove();
    }
}

export function updateStatsUI(stats) {
    statsList.innerHTML = `
        <li><span>Documents:</span> <span class="stats-val">${stats.document_count}</span></li>
        <li><span>LLM:</span> <span class="stats-val">${stats.llm_model}</span></li>
        <li><span>Embedding:</span> <span class="stats-val">${stats.embedding_model}</span></li>
        <li><span>Chunk Size:</span> <span class="stats-val">${stats.chunk_size}</span></li>
    `;
}

export function showIngestStatus(message, isError = false) {
    ingestStatus.textContent = message;
    ingestStatus.className = `status-msg text-sm mt-1 ${isError ? 'status-error' : 'status-success'}`;
    ingestStatus.classList.remove('hidden');
    
    setTimeout(() => {
        ingestStatus.classList.add('hidden');
    }, 5000);
}

export function setInputState(disabled) {
    chatInput.disabled = disabled;
    sendBtn.disabled = disabled;
    if (!disabled) {
        chatInput.focus();
    }
}

export function clearInput() {
    chatInput.value = '';
}

function scrollToBottom() {
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

function escapeHTML(str) {
    return str.replace(/[&<>'"]/g, 
        tag => ({
            '&': '&amp;',
            '<': '&lt;',
            '>': '&gt;',
            "'": '&#39;',
            '"': '&quot;'
        }[tag])
    );
}
