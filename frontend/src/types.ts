// TypeScript interfaces for API communication

export interface Source {
  document: string;
  section: string;
  chunk_id: string;
}

export interface AskRequest {
  question: string;
}

export interface TokenUsage {
  prompt_tokens: number;
  completion_tokens: number;
  total_tokens: number;
}

export interface AskResponse {
  answer: string;
  sources: Source[];
  latency_ms: number;
  token_usage?: TokenUsage;
}

export interface HealthResponse {
  status: string;
  documents_loaded: number;
}

export interface ApiError {
  detail: string;
}

// Query History
export interface HistoryEntry {
  id: string;
  question: string;
  answer: string;
  sources: Source[];
  latency_ms: number;
  token_usage?: TokenUsage;
  timestamp: Date;
  feedback?: 'up' | 'down';
}

// Feedback
export type FeedbackType = 'up' | 'down' | null;
