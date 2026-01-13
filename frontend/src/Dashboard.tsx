import { useState, useEffect } from 'react';
import './Dashboard.css';

interface EvalResult {
    question: string;
    answer: string;
    sources: { document: string; section: string }[];
    latency_ms: number;
    keyword_score: number;
    source_score: number;
    passed: boolean;
}

interface EvalReport {
    summary: {
        total_questions: number;
        passed: number;
        failed: number;
        pass_rate: number;
    };
    accuracy: {
        avg_keyword_score: number;
        avg_source_score: number;
    };
    latency: {
        avg_ms: number;
        p50_ms: number;
        p95_ms: number;
    };
    categories: Record<string, { passed: number; total: number }>;
    results: EvalResult[];
}

interface DashboardProps {
    onBack: () => void;
}

export default function Dashboard({ onBack }: DashboardProps) {
    const [report, setReport] = useState<EvalReport | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

    useEffect(() => {
        fetch('http://localhost:8001/dashboard')
            .then(res => res.ok ? res.json() : Promise.reject('No results'))
            .then(setReport)
            .catch(() => setError('No evaluation results. Run: python evaluation/evaluate.py'))
            .finally(() => setLoading(false));
    }, []);

    if (loading) {
        return (
            <div className="dashboard">
                <div className="loading-state">
                    <div className="spinner"></div>
                    <p>Loading...</p>
                </div>
            </div>
        );
    }

    return (
        <div className="dashboard">
            <header className="dashboard-header">
                <button className="back-button" onClick={onBack}>← Back to Chat</button>
                <h1>📊 RAG Quality Metrics</h1>
                <div className="last-updated">
                    {report ? `${report.summary.total_questions} tests evaluated` : ''}
                </div>
            </header>

            {error && <div className="error-banner">{error}</div>}

            {report && (
                <>
                    <section className="metrics-grid">
                        <div className={`metric-card highlight ${report.summary.pass_rate >= 0.8 ? 'success' : 'warning'}`}>
                            <div className="metric-value">{(report.summary.pass_rate * 100).toFixed(0)}%</div>
                            <div className="metric-label">Pass Rate</div>
                            <div className="metric-detail">{report.summary.passed}/{report.summary.total_questions} passed</div>
                        </div>
                        <div className="metric-card">
                            <div className="metric-value">{(report.accuracy.avg_keyword_score * 100).toFixed(0)}%</div>
                            <div className="metric-label">Accuracy</div>
                            <div className="metric-detail">Keyword match</div>
                        </div>
                        <div className="metric-card">
                            <div className="metric-value">{(report.accuracy.avg_source_score * 100).toFixed(0)}%</div>
                            <div className="metric-label">Citation</div>
                            <div className="metric-detail">Correct sources</div>
                        </div>
                        <div className="metric-card">
                            <div className="metric-value">{(report.latency.avg_ms / 1000).toFixed(1)}s</div>
                            <div className="metric-label">Latency</div>
                            <div className="metric-detail">P50: {(report.latency.p50_ms / 1000).toFixed(1)}s</div>
                        </div>
                    </section>

                    <section className="categories-section">
                        <h2>By Category</h2>
                        <div className="categories-grid">
                            {Object.entries(report.categories).map(([cat, stats]) => {
                                const rate = stats.passed / stats.total;
                                return (
                                    <div key={cat} className={`category-chip ${rate === 1 ? 'pass' : rate === 0 ? 'fail' : 'partial'}`}>
                                        <span className="cat-icon">{rate === 1 ? '✅' : rate === 0 ? '❌' : '⚠️'}</span>
                                        <span className="cat-name">{cat}</span>
                                        <span className="cat-score">{stats.passed}/{stats.total}</span>
                                    </div>
                                );
                            })}
                        </div>
                    </section>

                    <section className="results-section">
                        <h2>Test Results</h2>
                        <div className="results-list">
                            {report.results.map((r, i) => (
                                <div key={i} className={`result-row ${r.passed ? 'pass' : 'fail'}`}>
                                    <span className="result-icon">{r.passed ? '✅' : '❌'}</span>
                                    <span className="result-question">{r.question}</span>
                                    <span className="result-latency">{r.latency_ms}ms</span>
                                </div>
                            ))}
                        </div>
                    </section>
                </>
            )}
        </div>
    );
}
