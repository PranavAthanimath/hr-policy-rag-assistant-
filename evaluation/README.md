# Evaluation Framework

This directory contains the evaluation framework for measuring RAG system performance.

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run evaluation (requires backend running at localhost:8000)
python evaluate.py
```

## What It Tests

The evaluation runs **10 test questions** across 5 categories:

| Category | Description | Example |
|----------|-------------|---------|
| **PPE** | Personal Protective Equipment | "What PPE is required in high-voltage areas?" |
| **Emergency** | Emergency procedures | "What should I do in case of fire?" |
| **Incident** | Incident reporting | "What is the incident reporting procedure?" |
| **LOTO** | Lockout/Tagout | "What are the LOTO requirements?" |
| **Negative** | Should NOT find answer | "What is the pet policy?" |

## Metrics

### Accuracy Metrics
- **Keyword Score**: % of expected keywords found in answer
- **Source Score**: % of expected documents cited
- **Pass Rate**: % of questions passing all criteria

### Latency Metrics
- **P50**: Median response time
- **P95**: 95th percentile response time
- **Average**: Mean response time

## Output

Results are saved to `results.json` with full details:

```json
{
  "summary": {
    "total_questions": 10,
    "passed": 9,
    "pass_rate": 0.9
  },
  "latency": {
    "p50_ms": 1500,
    "p95_ms": 3000
  },
  "categories": {
    "ppe": {"passed": 1, "total": 1},
    "negative": {"passed": 2, "total": 2}
  }
}
```

## Integration with CI/CD

The evaluation script returns exit code 0 if pass rate ≥80%, else exit code 1:

```yaml
- name: Run RAG Evaluation
  run: |
    python evaluation/evaluate.py
    if [ $? -ne 0 ]; then
      echo "Evaluation failed!"
      exit 1
    fi
```
