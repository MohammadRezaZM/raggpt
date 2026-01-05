let currentNationalId = '';

function login() {
    const nationalId = document.getElementById('national-id').value.trim();
    const errorDiv = document.getElementById('login-error');
    
    if (nationalId.length !== 10 || !/^\d+$/.test(nationalId)) {
        errorDiv.textContent = '?? ??? ???? 10 ??? ????';
        return;
    }
    
    fetch('/api/login', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({ national_id: nationalId })
    })
    .then(response => response.json())
    .then(data => {
        if (data.status === 'success') {
            currentNationalId = nationalId;
            document.getElementById('login-page').classList.remove('active');
            document.getElementById('chat-page').classList.add('active');
            loadHistory();
        } else {
            errorDiv.textContent = data.detail || '??? ?? ????';
        }
    })
    .catch(error => {
        errorDiv.textContent = '??? ?? ??????? ?????? ?? ????';
        console.error('Error:', error);
    });
}

function logout() {
    currentNationalId = '';
    document.getElementById('chat-messages').innerHTML = '';
    document.getElementById('message-input').value = '';
    document.getElementById('national-id').value = '';
    document.getElementById('chat-page').classList.remove('active');
    document.getElementById('login-page').classList.add('active');
}

function sendMessage() {
    const input = document.getElementById('message-input');
    const message = input.value.trim();
    
    if (!message) return;
    
    addMessage(message, 'user');
    input.value = '';
    
    const button = document.querySelector('.chat-input button');
    button.disabled = true;
    button.textContent = 'در حال پردازش...';
    
    // Create thinking message container
    const thinkingId = 'thinking-' + Date.now();
    addThinkingMessage(thinkingId);
    
    // Use EventSource for SSE
    const settings = getSettings();
    const requestBody = JSON.stringify({
        national_id: currentNationalId,
        message: message,
        enable_chatgpt: settings.enableChatGPT
    });
    
    // Use fetch with ReadableStream for SSE
    fetch('/api/chat', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: requestBody
    })
    .then(response => {
        if (!response.ok) {
            throw new Error('Network response was not ok');
        }
        return response.body;
    })
    .then(body => {
        const reader = body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';
        let finalResponse = null;
        
        function readStream() {
            return reader.read().then(({ done, value }) => {
                if (done) {
                    // Remove thinking message and show final response
                    removeThinkingMessage(thinkingId);
                    if (finalResponse) {
                        addMessage(finalResponse.text || finalResponse, 'bot', finalResponse.timings);
                    }
                    button.disabled = false;
                    button.textContent = 'ارسال';
                    return;
                }
                
                buffer += decoder.decode(value, { stream: true });
                const lines = buffer.split('\n');
                buffer = lines.pop(); // Keep incomplete line in buffer
                
                for (const line of lines) {
                    if (line.startsWith('data: ')) {
                        const data = line.slice(6);
                        if (data === '[DONE]') {
                            continue;
                        }
                        
                        try {
                            const jsonData = JSON.parse(data);
                            if (jsonData.type === 'progress') {
                                updateThinkingMessage(thinkingId, jsonData);
                            } else if (jsonData.type === 'total_time') {
                                updateTotalTime(thinkingId, jsonData.duration);
                            } else if (jsonData.type === 'response') {
                                finalResponse = {
                                    text: jsonData.response,
                                    timings: jsonData.timings || {}
                                };
                            } else if (jsonData.type === 'error') {
                                removeThinkingMessage(thinkingId);
                                addMessage('خطا در پردازش: ' + jsonData.message, 'bot');
                                button.disabled = false;
                                button.textContent = 'ارسال';
                                return;
                            }
                        } catch (e) {
                            console.error('Error parsing SSE data:', e);
                        }
                    }
                }
                
                return readStream();
            });
        }
        
        return readStream();
    })
    .catch(error => {
        removeThinkingMessage(thinkingId);
        addMessage('خطا در ارتباط با سرور', 'bot');
        console.error('Error:', error);
        button.disabled = false;
        button.textContent = 'ارسال';
    });
}

function addMessage(text, sender, timings = null) {
    // Check settings to determine if timings should be shown
    const settings = getSettings();
    const messagesDiv = document.getElementById('chat-messages');
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${sender}`;
    
    const now = new Date();
    const time = now.toLocaleTimeString('fa-IR', { hour: '2-digit', minute: '2-digit' });
    
    // Handle both string and object responses
    const messageText = typeof text === 'string' ? text : (text.text || text);
    const messageTimings = timings || (typeof text === 'object' && text.timings ? text.timings : null);
    
    let timingsHtml = '';
    if (messageTimings && Object.keys(messageTimings).length > 0 && sender === 'bot' && settings.showTimings) {
        // ساخت بخش LLM با جزئیات
        let llmDetailsHtml = '';
        if (messageTimings.llm_preparation || messageTimings.llm_processing || messageTimings.llm_total) {
            const llmFuncName = messageTimings.llm_func || 'LLMService.generate_response';
            llmDetailsHtml = `
                <div class="timing-item llm-item">
                    <div class="timing-line">
                        <span class="timing-label">
                            <span class="func-name">${llmFuncName}</span>
                            <span class="func-desc">(ارسال به مدل زبانی و دریافت جواب)</span>
                        </span>
                        <span class="timing-value">${messageTimings.llm_total ? messageTimings.llm_total.toFixed(0) : 'N/A'}ms</span>
                    </div>
                </div>
                <div class="llm-details">
                    ${messageTimings.llm_preparation ? `
                        <div class="timing-sub-item">
                            <span class="timing-sub-label">
                                <span class="func-name-small">${messageTimings.llm_preparation_func || 'LLMService._client()'}</span>
                                <span class="func-desc-small">(آماده‌سازی و ارسال)</span>
                            </span>
                            <span class="timing-sub-value">${messageTimings.llm_preparation.toFixed(0)}ms</span>
                        </div>
                    ` : ''}
                    ${messageTimings.llm_processing ? `
                        <div class="timing-sub-item">
                            <span class="timing-sub-label">
                                <span class="func-name-small">${messageTimings.llm_processing_func || 'Llama.__call__()'}</span>
                                <span class="func-desc-small">(پردازش و دریافت)</span>
                            </span>
                            <span class="timing-sub-value">${messageTimings.llm_processing.toFixed(0)}ms</span>
                        </div>
                    ` : ''}
                </div>
            `;
        } else if (messageTimings.llm_generation) {
            // Fallback برای backward compatibility
            llmDetailsHtml = `<div class="timing-item"><span class="timing-label">ارسال به مدل زبانی و دریافت جواب:</span> <span class="timing-value">${messageTimings.llm_generation.toFixed(0)}ms</span></div>`;
        }
        
        const vectorFuncName = messageTimings.vector_search_func || 'RAGService.search_similar + RAGService.search_knowledge_base';
        const ragFuncName = messageTimings.rag_save_func || 'RAGService.add_conversation';
        
        timingsHtml = `
            <div class="timing-info">
                <div class="timing-header">⏱ زمان اجرای مراحل:</div>
                <div class="timing-items">
                    ${messageTimings.vector_search ? `
                        <div class="timing-item">
                            <span class="timing-label">
                                <span class="func-name">${vectorFuncName}</span>
                                <span class="func-desc">(تبدیل به وکتور و بازیابی از پایگاه دانش)</span>
                            </span>
                            <span class="timing-value">${messageTimings.vector_search.toFixed(0)}ms</span>
                        </div>
                    ` : ''}
                    ${llmDetailsHtml}
                    ${messageTimings.rag_save ? `
                        <div class="timing-item">
                            <span class="timing-label">
                                <span class="func-name">${ragFuncName}</span>
                                <span class="func-desc">(ذخیره در RAG)</span>
                            </span>
                            <span class="timing-value">${messageTimings.rag_save.toFixed(0)}ms</span>
                        </div>
                    ` : ''}
                </div>
            </div>
        `;
    }
    
    messageDiv.innerHTML = `
        <div class="message-content">${messageText}</div>
        ${timingsHtml}
        <div class="message-time">${time}</div>
    `;
    
    messagesDiv.appendChild(messageDiv);
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
}

function addThinkingMessage(thinkingId) {
    const messagesDiv = document.getElementById('chat-messages');
    const thinkingDiv = document.createElement('div');
    thinkingDiv.id = thinkingId;
    thinkingDiv.className = 'message bot thinking-message';
    
    thinkingDiv.innerHTML = `
        <div class="message-content thinking-content">
            <div class="thinking-header">در حال پردازش...</div>
            <div class="thinking-steps"></div>
        </div>
    `;
    
    messagesDiv.appendChild(thinkingDiv);
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
}

function updateThinkingMessage(thinkingId, progressData) {
    const thinkingDiv = document.getElementById(thinkingId);
    if (!thinkingDiv) return;
    
    const stepsDiv = thinkingDiv.querySelector('.thinking-steps');
    if (!stepsDiv) return;
    
    // Check if step already exists
    let stepDiv = stepsDiv.querySelector(`[data-step="${progressData.step}"]`);
    
    if (!stepDiv) {
        // Create new step
        stepDiv = document.createElement('div');
        stepDiv.className = 'thinking-step';
        stepDiv.setAttribute('data-step', progressData.step);
        stepsDiv.appendChild(stepDiv);
    }
    
    // Update step content
    const durationText = progressData.duration ? ` (${progressData.duration.toFixed(0)}ms)` : '';
    const detailsText = progressData.details ? ` - ${progressData.details}` : '';
    
    // اگر این step "ساخت prompt" است و details (prompt) دارد، دکمه نمایش prompt اضافه کن (اگر تنظیمات اجازه دهد)
    const settings = getSettings();
    let promptButton = '';
    if (progressData.step === 'ساخت prompt' && progressData.details && progressData.details.length > 100 && settings.showPrompts) {
        promptButton = `<button class="show-prompt-btn" onclick="togglePrompt('${thinkingId}', '${progressData.step}')">نمایش Prompt ارسالی به LLM</button>`;
    }
    
    stepDiv.innerHTML = `
        <span class="thinking-step-name">${progressData.step}</span>
        <span class="thinking-step-duration">${durationText}</span>
        ${progressData.details && progressData.details.length <= 100 ? `<span class="thinking-step-details">${detailsText}</span>` : ''}
        ${promptButton}
    `;
    stepDiv.classList.add('completed');
    
    // اگر prompt وجود دارد، آن را در یک data attribute به صورت base64 ذخیره کن
    if (progressData.step === 'ساخت prompt' && progressData.details && progressData.details.length > 100) {
        try {
            const promptBase64 = btoa(unescape(encodeURIComponent(progressData.details)));
            stepDiv.setAttribute('data-prompt-base64', promptBase64);
        } catch (e) {
            console.error('Error encoding prompt:', e);
        }
    }
    
    // Scroll to bottom
    const messagesDiv = document.getElementById('chat-messages');
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
}

function updateTotalTime(thinkingId, totalDuration) {
    const thinkingDiv = document.getElementById(thinkingId);
    if (!thinkingDiv) return;
    
    const headerDiv = thinkingDiv.querySelector('.thinking-header');
    if (headerDiv) {
        headerDiv.textContent = `در حال پردازش... (زمان کل: ${totalDuration.toFixed(0)}ms)`;
    }
    
    // Also add a total time step at the end
    const stepsDiv = thinkingDiv.querySelector('.thinking-steps');
    if (stepsDiv) {
        let totalStepDiv = stepsDiv.querySelector('[data-step="total"]');
        if (!totalStepDiv) {
            totalStepDiv = document.createElement('div');
            totalStepDiv.className = 'thinking-step total-time-step';
            totalStepDiv.setAttribute('data-step', 'total');
            stepsDiv.appendChild(totalStepDiv);
        }
        totalStepDiv.innerHTML = `
            <span class="thinking-step-name">⏱ زمان کل فرآیند</span>
            <span class="thinking-step-duration">(${totalDuration.toFixed(0)}ms)</span>
        `;
        totalStepDiv.classList.add('completed');
    }
    
    // Scroll to bottom
    const messagesDiv = document.getElementById('chat-messages');
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
}

function removeThinkingMessage(thinkingId) {
    const thinkingDiv = document.getElementById(thinkingId);
    if (thinkingDiv) {
        thinkingDiv.remove();
    }
}

function togglePrompt(thinkingId, stepName) {
    const thinkingDiv = document.getElementById(thinkingId);
    if (!thinkingDiv) return;
    
    const stepDiv = thinkingDiv.querySelector(`[data-step="${stepName}"]`);
    if (!stepDiv) return;
    
    const promptBase64 = stepDiv.getAttribute('data-prompt-base64');
    if (!promptBase64) return;
    
    // Decode prompt
    let prompt = '';
    try {
        prompt = decodeURIComponent(escape(atob(promptBase64)));
    } catch (e) {
        console.error('Error decoding prompt:', e);
        return;
    }
    
    // بررسی کن که آیا prompt container وجود دارد یا نه
    let promptContainer = stepDiv.querySelector('.prompt-container');
    
    if (promptContainer) {
        // اگر وجود دارد، آن را toggle کن
        if (promptContainer.style.display === 'none') {
            promptContainer.style.display = 'block';
            stepDiv.querySelector('.show-prompt-btn').textContent = 'مخفی کردن Prompt';
        } else {
            promptContainer.style.display = 'none';
            stepDiv.querySelector('.show-prompt-btn').textContent = 'نمایش Prompt ارسالی به LLM';
        }
    } else {
        // اگر وجود ندارد، آن را ایجاد کن
        promptContainer = document.createElement('div');
        promptContainer.className = 'prompt-container';
        
        const header = document.createElement('div');
        header.className = 'prompt-header';
        header.textContent = 'Prompt ارسالی به LLM (با همان فرمت اصلی):';
        
        const content = document.createElement('pre');
        content.className = 'prompt-content';
        content.textContent = prompt;
        
        promptContainer.appendChild(header);
        promptContainer.appendChild(content);
        stepDiv.appendChild(promptContainer);
        stepDiv.querySelector('.show-prompt-btn').textContent = 'مخفی کردن Prompt';
    }
    
    // Scroll to bottom
    const messagesDiv = document.getElementById('chat-messages');
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
}

function loadHistory() {
    fetch(`/api/history/${currentNationalId}`)
        .then(response => response.json())
        .then(data => {
            const messagesDiv = document.getElementById('chat-messages');
            messagesDiv.innerHTML = '';
            
            data.conversations.reverse().forEach(conv => {
                addMessage(conv.user_message, 'user');
                addMessage(conv.bot_response, 'bot');
            });
        })
        .catch(error => {
            console.error('Error loading history:', error);
        });
}

// Settings management
const SETTINGS_KEY = 'samiz_settings';

function getSettings() {
    try {
        const settings = localStorage.getItem(SETTINGS_KEY);
        return settings ? JSON.parse(settings) : {
            showTimings: true,
            showPrompts: true,
            enableChatGPT: false
        };
    } catch (e) {
        return {
            showTimings: true,
            showPrompts: true,
            enableChatGPT: false
        };
    }
}

function showSettings() {
    if (confirm('آیا می‌خواهید به پنل تنظیمات بروید؟')) {
        window.location.href = '/admin';
    }
}

// ????? ?? Enter
document.addEventListener('DOMContentLoaded', function() {
    document.getElementById('message-input').addEventListener('keypress', function(e) {
        if (e.key === 'Enter') {
            sendMessage();
        }
    });

    document.getElementById('national-id').addEventListener('keypress', function(e) {
        if (e.key === 'Enter') {
            login();
        }
    });
});
