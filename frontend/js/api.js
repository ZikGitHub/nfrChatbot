// api.js
const API_BASE = '';

export async function sendMessage(query, useSearch) {
    try {
        const response = await fetch(`${API_BASE}/chat`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ query, search: useSearch })
        });
        
        if (!response.ok) throw new Error('API request failed');
        return await response.json();
    } catch (error) {
        console.error("Chat Error:", error);
        throw error;
    }
}

export async function ingestUrl(url) {
    try {
        const response = await fetch(`${API_BASE}/ingest`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ url })
        });
        
        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.detail || 'Failed to ingest URL');
        }
        return await response.json();
    } catch (error) {
        console.error("Ingest Error:", error);
        throw error;
    }
}

export async function getStats() {
    try {
        const response = await fetch(`${API_BASE}/stats`);
        if (!response.ok) throw new Error('Failed to fetch stats');
        return await response.json();
    } catch (error) {
        console.error("Stats Error:", error);
        throw error;
    }
}
