// API client for backend communication

import { AskRequest, AskResponse, HealthResponse, Source, TokenUsage } from './types';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8001';

// Standard (non-streaming) question API
export async function askQuestion(question: string): Promise<AskResponse> {
    const request: AskRequest = { question };

    const response = await fetch(`${API_BASE_URL}/ask`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(request),
    });

    if (!response.ok) {
        const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
        throw new Error(error.detail || `HTTP error ${response.status}`);
    }

    return response.json();
}

// Streaming response callbacks
export interface StreamCallbacks {
    onSources: (sources: Source[]) => void;
    onToken: (token: string) => void;
    onDone: (latencyMs: number, tokenUsage?: TokenUsage) => void;
    onError: (error: Error) => void;
}

// Streaming question API using fetch + ReadableStream (works with POST)
export async function askQuestionStream(
    question: string,
    callbacks: StreamCallbacks
): Promise<void> {
    const request: AskRequest = { question };

    try {
        const response = await fetch(`${API_BASE_URL}/ask/stream`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(request),
        });

        if (!response.ok) {
            const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
            throw new Error(error.detail || `HTTP error ${response.status}`);
        }

        const reader = response.body?.getReader();
        if (!reader) {
            throw new Error('No response body');
        }

        const decoder = new TextDecoder();
        let buffer = '';

        while (true) {
            const { done, value } = await reader.read();

            if (done) break;

            buffer += decoder.decode(value, { stream: true });

            // Process complete SSE events
            const lines = buffer.split('\n\n');
            buffer = lines.pop() || ''; // Keep incomplete event in buffer

            for (const event of lines) {
                if (!event.trim()) continue;

                const eventLines = event.split('\n');
                let eventType = '';
                let eventData = '';

                for (const line of eventLines) {
                    if (line.startsWith('event: ')) {
                        eventType = line.slice(7);
                    } else if (line.startsWith('data: ')) {
                        eventData = line.slice(6);
                    }
                }

                if (!eventType || !eventData) continue;

                try {
                    const data = JSON.parse(eventData);

                    switch (eventType) {
                        case 'sources':
                            callbacks.onSources(data as Source[]);
                            break;
                        case 'token':
                            callbacks.onToken(data.content);
                            break;
                        case 'done':
                            callbacks.onDone(data.latency_ms, data.token_usage);
                            break;
                    }
                } catch (e) {
                    console.warn('Failed to parse SSE data:', e);
                }
            }
        }
    } catch (error) {
        callbacks.onError(error instanceof Error ? error : new Error('Unknown error'));
    }
}

export async function checkHealth(): Promise<HealthResponse> {
    const response = await fetch(`${API_BASE_URL}/health`);

    if (!response.ok) {
        throw new Error(`Health check failed: ${response.status}`);
    }

    return response.json();
}
