import { useState, FormEvent, useRef, useCallback } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { askQuestionStream } from './api';
import { Source, TokenUsage, HistoryEntry, FeedbackType } from './types';
import Dashboard from './Dashboard';
import './index.css';

// Sample questions for onboarding - updated for HR focus
const SAMPLE_QUESTIONS = [
    "What is Tesla's 401k match?",
    "How many vacation days do I get after 3 years?",
    "What happens on my first day at Tesla?",
    "What is the parental leave policy?",
    "Was ist der Urlaubsanspruch bei Tesla?"
];

function App() {
    const [question, setQuestion] = useState('');
    const [answer, setAnswer] = useState('');
    const [sources, setSources] = useState<Source[]>([]);
    const [latencyMs, setLatencyMs] = useState<number | null>(null);
    const [tokenUsage, setTokenUsage] = useState<TokenUsage | null>(null);
    const [loading, setLoading] = useState(false);
    const [streaming, setStreaming] = useState(false);
    const [error, setError] = useState<string | null>(null);
    const [feedback, setFeedback] = useState<FeedbackType>(null);
    const [copied, setCopied] = useState(false);
    const [history, setHistory] = useState<HistoryEntry[]>([]);
    const [showHistory, setShowHistory] = useState(false);
    const [showDashboard, setShowDashboard] = useState(false);
    const answerRef = useRef<HTMLDivElement>(null);

    const handleCopy = useCallback(async () => {
        try {
            await navigator.clipboard.writeText(answer);
            setCopied(true);
            setTimeout(() => setCopied(false), 2000);
        } catch (err) {
            console.error('Failed to copy:', err);
        }
    }, [answer]);

    // If showing dashboard, render only the dashboard
    if (showDashboard) {
        return <Dashboard onBack={() => setShowDashboard(false)} />;
    }

    const handleSubmit = async (e: FormEvent) => {
        e.preventDefault();
        if (!question.trim()) return;
        await submitQuestion(question.trim());
    };

    const submitQuestion = async (q: string) => {
        setLoading(true);
        setStreaming(true);
        setError(null);
        setAnswer('');
        setSources([]);
        setLatencyMs(null);
        setTokenUsage(null);
        setFeedback(null);
        setCopied(false);
        setQuestion(q);

        let currentAnswer = '';
        let currentSources: Source[] = [];

        await askQuestionStream(q, {
            onSources: (newSources) => {
                setSources(newSources);
                currentSources = newSources;
            },
            onToken: (token) => {
                setLoading(false);
                currentAnswer += token;
                setAnswer(currentAnswer);
                if (answerRef.current) {
                    answerRef.current.scrollTop = answerRef.current.scrollHeight;
                }
            },
            onDone: (latency, usage) => {
                setLatencyMs(latency);
                setTokenUsage(usage || null);
                setStreaming(false);

                // Add to history
                const entry: HistoryEntry = {
                    id: Date.now().toString(),
                    question: q,
                    answer: currentAnswer,
                    sources: currentSources,
                    latency_ms: latency,
                    token_usage: usage,
                    timestamp: new Date()
                };
                setHistory(prev => [entry, ...prev].slice(0, 20)); // Keep last 20
            },
            onError: (err) => {
                setError(err.message);
                setLoading(false);
                setStreaming(false);
            }
        });
    };



    const handleFeedback = (type: 'up' | 'down') => {
        setFeedback(type);
        // Update history with feedback
        setHistory(prev => prev.map((entry, idx) =>
            idx === 0 ? { ...entry, feedback: type } : entry
        ));
    };

    const handleSampleClick = (sample: string) => {
        setQuestion(sample);
        submitQuestion(sample);
    };

    const handleHistoryClick = (entry: HistoryEntry) => {
        setQuestion(entry.question);
        setAnswer(entry.answer);
        setSources(entry.sources);
        setLatencyMs(entry.latency_ms);
        setTokenUsage(entry.token_usage || null);
        setFeedback(entry.feedback || null);
        setShowHistory(false);
        setError(null);
    };

    const hasResponse = answer || sources.length > 0;
    const showOnboarding = !hasResponse && !error && !loading;

    return (
        <div className="app">
            {/* Header */}
            <header className="header">
                <div className="header-content">
                    <h1>HR Assistant</h1>
                    <p>Ask questions about HR policies, benefits, and procedures</p>
                </div>
                <div className="header-actions">
                    <button
                        className="dashboard-toggle"
                        onClick={() => setShowDashboard(true)}
                        title="View Evaluation Dashboard"
                    >
                        📊 Dashboard
                    </button>
                    {history.length > 0 && (
                        <button
                            className="history-toggle"
                            onClick={() => setShowHistory(!showHistory)}
                            title="Query History"
                        >
                            <span className="history-icon">📜</span>
                            <span className="history-count">{history.length}</span>
                        </button>
                    )}
                </div>
            </header>

            {/* History Panel */}
            {showHistory && (
                <div className="history-panel">
                    <div className="history-header">
                        <h3>Recent Queries</h3>
                        <button className="close-history" onClick={() => setShowHistory(false)}>×</button>
                    </div>
                    <div className="history-list">
                        {history.map((entry) => (
                            <button
                                key={entry.id}
                                className="history-item"
                                onClick={() => handleHistoryClick(entry)}
                            >
                                <div className="history-question">{entry.question}</div>
                                <div className="history-meta">
                                    <span className="history-time">
                                        {new Date(entry.timestamp).toLocaleTimeString()}
                                    </span>
                                    {entry.feedback && (
                                        <span className={`history-feedback ${entry.feedback}`}>
                                            {entry.feedback === 'up' ? '👍' : '👎'}
                                        </span>
                                    )}
                                </div>
                            </button>
                        ))}
                    </div>
                </div>
            )}

            {/* Question Input */}
            <section className="question-section">
                <form onSubmit={handleSubmit}>
                    <div className="input-wrapper">
                        <input
                            type="text"
                            className="question-input"
                            value={question}
                            onChange={(e) => setQuestion(e.target.value)}
                            placeholder="e.g., What PPE is required in high-voltage battery areas?"
                            disabled={loading || streaming}
                        />
                        <button
                            type="submit"
                            className={`ask-button ${loading || streaming ? 'loading' : ''}`}
                            disabled={loading || streaming || !question.trim()}
                        >
                            {loading ? 'Thinking...' : streaming ? 'Streaming...' : 'Ask'}
                        </button>
                    </div>
                </form>
            </section>

            {/* Sample Questions */}
            {showOnboarding && (
                <section className="onboarding-section">
                    <div className="sample-questions">
                        <div className="sample-label">Try asking:</div>
                        <div className="sample-chips">
                            {SAMPLE_QUESTIONS.map((sample, idx) => (
                                <button
                                    key={idx}
                                    className="sample-chip"
                                    onClick={() => handleSampleClick(sample)}
                                >
                                    <span className="chip-icon">💡</span>
                                    {sample}
                                </button>
                            ))}
                        </div>
                    </div>
                </section>
            )}

            {/* Response Section */}
            <section className="answer-section">
                {/* Error State */}
                {error && (
                    <div className="error-message">
                        {error}
                    </div>
                )}

                {/* Answer Display */}
                {hasResponse && !error && (
                    <>
                        <div className="answer-card">
                            <div className="answer-header">
                                <span className="answer-label">Answer</span>
                                <div className="answer-badges">
                                    {latencyMs !== null ? (
                                        <span className="latency-badge">{latencyMs}ms</span>
                                    ) : (
                                        <span className="latency-badge streaming">● Streaming</span>
                                    )}
                                    {tokenUsage && (
                                        <span className="token-badge" title={`Prompt: ${tokenUsage.prompt_tokens} | Completion: ${tokenUsage.completion_tokens}`}>
                                            🪙 {tokenUsage.total_tokens} tokens
                                        </span>
                                    )}
                                </div>
                            </div>
                            <div className="answer-content" ref={answerRef}>
                                {answer ? (
                                    <ReactMarkdown remarkPlugins={[remarkGfm]}>
                                        {answer}
                                    </ReactMarkdown>
                                ) : (
                                    <div className="typing-indicator">
                                        <span></span>
                                        <span></span>
                                        <span></span>
                                    </div>
                                )}
                                {streaming && answer && (
                                    <span className="cursor">▋</span>
                                )}
                            </div>

                            {/* Action Buttons */}
                            {!streaming && answer && (
                                <div className="answer-actions">
                                    <button
                                        className={`action-btn copy-btn ${copied ? 'copied' : ''}`}
                                        onClick={handleCopy}
                                        title="Copy to clipboard"
                                    >
                                        {copied ? '✓ Copied' : '📋 Copy'}
                                    </button>
                                    <div className="feedback-buttons">
                                        <button
                                            className={`action-btn feedback-btn ${feedback === 'up' ? 'active' : ''}`}
                                            onClick={() => handleFeedback('up')}
                                            title="Helpful"
                                        >
                                            👍
                                        </button>
                                        <button
                                            className={`action-btn feedback-btn ${feedback === 'down' ? 'active' : ''}`}
                                            onClick={() => handleFeedback('down')}
                                            title="Not helpful"
                                        >
                                            👎
                                        </button>
                                    </div>
                                </div>
                            )}
                        </div>

                        {/* Citations */}
                        {sources.length > 0 && (
                            <div className="citations-section">
                                <div className="citations-header">
                                    Sources ({sources.length})
                                </div>
                                <div className="citations-list">
                                    {sources.map((source: Source, idx: number) => (
                                        <div key={idx} className="citation-item">
                                            <span className="citation-icon">📋</span>
                                            <div className="citation-details">
                                                <div className="citation-document">{source.document}</div>
                                                <div className="citation-section">{source.section}</div>
                                            </div>
                                        </div>
                                    ))}
                                </div>
                            </div>
                        )}
                    </>
                )}

                {/* Empty State */}
                {!hasResponse && !error && !loading && !showOnboarding && (
                    <div className="empty-state">
                        <div className="empty-state-icon">🔍</div>
                        <p>Ask a question about safety or compliance policies to get started</p>
                    </div>
                )}
            </section>

            {/* Footer */}
            <footer className="footer">
                Internal Tool — Answers are sourced from official policy documents
            </footer>
        </div>
    );
}

export default App;
