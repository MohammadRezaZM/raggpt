// Admin Panel JavaScript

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

function saveSettings(settings) {
    try {
        localStorage.setItem(SETTINGS_KEY, JSON.stringify(settings));
    } catch (e) {
        console.error('Error saving settings:', e);
    }
}

// Initialize settings on page load
document.addEventListener('DOMContentLoaded', function() {
    const settings = getSettings();

    // Set toggle states
    const showTimingsToggle = document.getElementById('show-timings');
    const showPromptsToggle = document.getElementById('show-prompts');
    const enableChatGPTToggle = document.getElementById('enable-chatgpt');

    if (showTimingsToggle) showTimingsToggle.checked = settings.showTimings;
    if (showPromptsToggle) showPromptsToggle.checked = settings.showPrompts;
    if (enableChatGPTToggle) enableChatGPTToggle.checked = settings.enableChatGPT;

    // Add event listeners
    if (showTimingsToggle) {
        showTimingsToggle.addEventListener('change', function() {
            const newSettings = getSettings();
            newSettings.showTimings = this.checked;
            saveSettings(newSettings);
            showMessage('تنظیمات نمایش زمان‌ها ذخیره شد', 'success');
        });
    }

    if (showPromptsToggle) {
        showPromptsToggle.addEventListener('change', function() {
            const newSettings = getSettings();
            newSettings.showPrompts = this.checked;
            saveSettings(newSettings);
            showMessage('تنظیمات نمایش promptها ذخیره شد', 'success');
        });
    }

    if (enableChatGPTToggle) {
        enableChatGPTToggle.addEventListener('change', function() {
            const newSettings = getSettings();
            newSettings.enableChatGPT = this.checked;
            saveSettings(newSettings);
            showMessage('تنظیمات ترکیب با ChatGPT ذخیره شد', 'success');
        });
    }

    // Load initial stats
    loadKbStats();
    loadLlmSettings();
});

// Knowledge Base functions
function loadKbStats() {
    const statsContent = document.querySelector('.stat-content');
    statsContent.innerHTML = '<div class="loading"></div>در حال بارگذاری...';

    fetch('/api/rag/stats')
        .then(response => response.json())
        .then(data => {
            if (data.status === 'success') {
                const stats = data.stats;
                statsContent.innerHTML = `
                    <p><strong>کل اسناد:</strong> ${stats.total_documents}</p>
                    <p><strong>دانش پایه:</strong> ${stats.knowledge_base}</p>
                    <p><strong>گفتگوها:</strong> ${stats.conversations}</p>
                `;
            } else {
                statsContent.innerHTML = '<p class="error">خطا در دریافت آمار</p>';
            }
        })
        .catch(error => {
            console.error('Error loading stats:', error);
            statsContent.innerHTML = '<p class="error">خطا در ارتباط با سرور</p>';
        });
}

function clearKb(type) {
    const typeNames = {
        'knowledge_base': 'دانش پایه',
        'conversations': 'گفتگوها',
        'all': 'همه'
    };

    if (!confirm(`آیا مطمئن هستید که می‌خواهید ${typeNames[type]} را پاک کنید؟ این عملیات غیرقابل برگشت است!`)) {
        return;
    }

    const btn = event.target;
    const originalText = btn.textContent;
    btn.textContent = 'در حال پاک‌سازی...';
    btn.disabled = true;

    fetch(`/api/rag/clear?clear_type=${type}`, {
        method: 'DELETE'
    })
    .then(response => response.json())
    .then(data => {
        if (data.status === 'success') {
            showMessage(`${data.deleted_count} مورد با موفقیت پاک شد`, 'success');
            loadKbStats(); // Refresh stats
        } else {
            showMessage('خطا در پاک‌سازی: ' + (data.detail || 'خطای ناشناخته'), 'error');
        }
    })
    .catch(error => {
        console.error('Error clearing KB:', error);
        showMessage('خطا در ارتباط با سرور', 'error');
    })
    .finally(() => {
        btn.textContent = originalText;
        btn.disabled = false;
    });
}

function searchKb() {
    const query = document.getElementById('search-query').value.trim();
    const topK = parseInt(document.getElementById('search-top-k').value);

    if (!query) {
        showMessage('لطفاً عبارت جستجو را وارد کنید', 'error');
        return;
    }

    if (topK < 1 || topK > 20) {
        showMessage('top_k باید بین 1 تا 20 باشد', 'error');
        return;
    }

    const resultsDiv = document.getElementById('search-results');
    resultsDiv.innerHTML = '<div class="loading"></div>در حال جستجو...';

    fetch(`/api/rag/search?query=${encodeURIComponent(query)}&top_k=${topK}`)
        .then(response => response.json())
        .then(data => {
            if (data.status === 'success') {
                if (data.results.length === 0) {
                    resultsDiv.innerHTML = '<p class="message info">نتیجه‌ای یافت نشد</p>';
                } else {
                    let html = '';
                    data.results.forEach(result => {
                        const metadata = result.metadata || {};
                        const source = metadata.source || 'نامشخص';
                        const type = metadata.type === 'knowledge_base' ? 'دانش پایه' : 'گفتگو';
                        const tags = metadata.tags ? metadata.tags.split(',').join(', ') : 'بدون تگ';

                        html += `
                            <div class="search-result-item">
                                <div class="search-result-meta">
                                    <span><strong>نوع:</strong> ${type}</span>
                                    <span><strong>منبع:</strong> ${source}</span>
                                    <span><strong>تگ‌ها:</strong> ${tags}</span>
                                </div>
                                <div class="search-result-content">
                                    ${result.content.length > 300 ? result.content.substring(0, 300) + '...' : result.content}
                                </div>
                            </div>
                        `;
                    });
                    resultsDiv.innerHTML = html;
                }
            } else {
                resultsDiv.innerHTML = '<p class="message error">خطا در جستجو</p>';
            }
        })
        .catch(error => {
            console.error('Error searching KB:', error);
            resultsDiv.innerHTML = '<p class="message error">خطا در ارتباط با سرور</p>';
        });
}

function ingestContent() {
    const content = document.getElementById('ingest-content').value.trim();
    const source = document.getElementById('ingest-source').value.trim();
    const tags = document.getElementById('ingest-tags').value.trim();

    if (!content) {
        showMessage('لطفاً محتوا را وارد کنید', 'error');
        return;
    }

    const btn = event.target;
    const originalText = btn.textContent;
    btn.textContent = 'در حال اینجست...';
    btn.disabled = true;

    const requestData = { content };
    if (source) requestData.source = source;
    if (tags) requestData.tags = tags.split(',').map(tag => tag.trim()).filter(tag => tag);

    fetch('/api/rag/ingest', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(requestData)
    })
    .then(response => response.json())
    .then(data => {
        if (data.status === 'success') {
            showMessage('محتوا با موفقیت اینجست شد', 'success');
            // Clear form
            document.getElementById('ingest-content').value = '';
            document.getElementById('ingest-source').value = '';
            document.getElementById('ingest-tags').value = '';
            loadKbStats(); // Refresh stats
        } else {
            showMessage('خطا در اینجست: ' + (data.detail || 'خطای ناشناخته'), 'error');
        }
    })
    .catch(error => {
        console.error('Error ingesting content:', error);
        showMessage('خطا در ارتباط با سرور', 'error');
    })
    .finally(() => {
        btn.textContent = originalText;
        btn.disabled = false;
    });
}

function showMessage(message, type = 'info') {
    // Remove existing messages
    const existingMessages = document.querySelectorAll('.message');
    existingMessages.forEach(msg => msg.remove());

    // Create new message
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${type}`;
    messageDiv.textContent = message;

    // Insert at top of admin-content
    const adminContent = document.querySelector('.admin-content');
    if (adminContent) {
        adminContent.insertBefore(messageDiv, adminContent.firstChild);

        // Auto-remove after 5 seconds
        setTimeout(() => {
            if (messageDiv.parentNode) {
                messageDiv.remove();
            }
        }, 5000);
    }
}

// LLM Settings functions
function loadLlmSettings() {
    const headers = { 'X-Admin-Password': 'Samiz123!@#' };

    fetch('/api/admin/llm-settings', { headers })
        .then(response => response.json())
        .then(data => {
            if (data.status === 'success') {
                const settings = data.settings;

                // Set values in form
                document.getElementById('llm-max-tokens').value = settings.max_tokens;
                document.getElementById('llm-temperature').value = settings.temperature;
                document.getElementById('llm-top-p').value = settings.top_p;
                document.getElementById('llm-repeat-penalty').value = settings.repeat_penalty;
                document.getElementById('llm-n-ctx').value = settings.n_ctx;
                document.getElementById('llm-n-threads').value = settings.n_threads;
                document.getElementById('llm-n-batch').value = settings.n_batch;

                showMessage('تنظیمات LLM بارگذاری شد', 'success');
            } else {
                showMessage('خطا در دریافت تنظیمات LLM', 'error');
            }
        })
        .catch(error => {
            console.error('Error loading LLM settings:', error);
            showMessage('خطا در ارتباط با سرور', 'error');
        });
}

function saveLlmSettings() {
    // Collect form data
    const settings = {
        max_tokens: parseInt(document.getElementById('llm-max-tokens').value),
        temperature: parseFloat(document.getElementById('llm-temperature').value),
        top_p: parseFloat(document.getElementById('llm-top-p').value),
        repeat_penalty: parseFloat(document.getElementById('llm-repeat-penalty').value),
        n_ctx: parseInt(document.getElementById('llm-n-ctx').value),
        n_threads: parseInt(document.getElementById('llm-n-threads').value),
        n_batch: parseInt(document.getElementById('llm-n-batch').value)
    };

    // Validate ranges
    if (settings.max_tokens < 1 || settings.max_tokens > 1000) {
        showMessage('max_tokens باید بین 1 تا 1000 باشد', 'error');
        return;
    }
    if (settings.temperature < 0.0 || settings.temperature > 2.0) {
        showMessage('temperature باید بین 0.0 تا 2.0 باشد', 'error');
        return;
    }
    if (settings.top_p < 0.0 || settings.top_p > 1.0) {
        showMessage('top_p باید بین 0.0 تا 1.0 باشد', 'error');
        return;
    }
    if (settings.repeat_penalty < 0.0 || settings.repeat_penalty > 2.0) {
        showMessage('repeat_penalty باید بین 0.0 تا 2.0 باشد', 'error');
        return;
    }
    if (settings.n_ctx < 512 || settings.n_ctx > 32768) {
        showMessage('n_ctx باید بین 512 تا 32768 باشد', 'error');
        return;
    }
    if (settings.n_threads < 1 || settings.n_threads > 16) {
        showMessage('n_threads باید بین 1 تا 16 باشد', 'error');
        return;
    }
    if (settings.n_batch < 1 || settings.n_batch > 512) {
        showMessage('n_batch باید بین 1 تا 512 باشد', 'error');
        return;
    }

    const headers = {
        'Content-Type': 'application/json',
        'X-Admin-Password': 'Samiz123!@#'
    };

    const btn = event.target;
    const originalText = btn.textContent;
    btn.textContent = 'در حال ذخیره...';
    btn.disabled = true;

    fetch('/api/admin/llm-settings', {
        method: 'POST',
        headers: headers,
        body: JSON.stringify(settings)
    })
    .then(response => response.json())
    .then(data => {
        if (data.status === 'success') {
            showMessage('تنظیمات LLM با موفقیت ذخیره شد. برای اعمال تغییرات، سرور را ری‌استارت کنید.', 'success');
        } else {
            showMessage('خطا در ذخیره تنظیمات: ' + (data.detail || 'خطای ناشناخته'), 'error');
        }
    })
    .catch(error => {
        console.error('Error saving LLM settings:', error);
        showMessage('خطا در ارتباط با سرور', 'error');
    })
    .finally(() => {
        btn.textContent = originalText;
        btn.disabled = false;
    });
}


