// app.js
import { initTheme } from './theme.js';
import * as api from './api.js';
import * as ui from './ui.js';

document.addEventListener('DOMContentLoaded', () => {
    // Initialize Theme
    initTheme();

    // DOM Elements
    const chatForm = document.getElementById('chat-form');
    const chatInput = document.getElementById('chat-input');
    const useSearchToggle = document.getElementById('use-search');
    
    const ingestForm = document.getElementById('ingest-form');
    const ingestUrlInput = document.getElementById('ingest-url');
    const refreshStatsBtn = document.getElementById('refresh-stats');

    // Initial Load
    loadStats();

    // Auto-resize textarea
    chatInput.addEventListener('input', function() {
        this.style.height = 'auto';
        this.style.height = (this.scrollHeight) + 'px';
        if(this.value === '') {
            this.style.height = 'auto';
        }
    });

    // Handle Enter key to submit
    chatInput.addEventListener('keydown', function(e) {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            chatForm.dispatchEvent(new Event('submit'));
        }
    });

    // Chat Submission
    chatForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const query = chatInput.value.trim();
        if (!query) return;

        const useSearch = useSearchToggle.checked;

        // UI Updates
        ui.appendUserMessage(query);
        ui.clearInput();
        chatInput.style.height = 'auto';
        ui.setInputState(true);
        ui.showTypingIndicator();

        try {
            const result = await api.sendMessage(query, useSearch);
            ui.removeTypingIndicator();
            ui.appendBotMessage(result.response, result.sources);
        } catch (error) {
            ui.removeTypingIndicator();
            ui.appendBotMessage("Sorry, I encountered an error while processing your request. Ensure the backend is running.");
        } finally {
            ui.setInputState(false);
        }
    });

    // URL Ingestion
    ingestForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const url = ingestUrlInput.value.trim();
        if (!url) return;

        const submitBtn = ingestForm.querySelector('button');
        submitBtn.disabled = true;
        submitBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Ingesting...';

        try {
            const result = await api.ingestUrl(url);
            ui.showIngestStatus(`Success: ${result.chunks_indexed} chunks indexed.`, false);
            ingestUrlInput.value = '';
            // Refresh stats after ingestion
            await loadStats();
        } catch (error) {
            ui.showIngestStatus(`Error: ${error.message}`, true);
        } finally {
            submitBtn.disabled = false;
            submitBtn.innerHTML = '<i class="fa-solid fa-cloud-arrow-up"></i> Ingest URL';
        }
    });

    // Refresh Stats
    refreshStatsBtn.addEventListener('click', loadStats);

    async function loadStats() {
        const icon = refreshStatsBtn.querySelector('i');
        icon.classList.add('fa-spin');
        try {
            const stats = await api.getStats();
            ui.updateStatsUI(stats);
        } catch (error) {
            document.getElementById('stats-list').innerHTML = '<li>Error loading stats. Is backend running?</li>';
        } finally {
            icon.classList.remove('fa-spin');
        }
    }
});
