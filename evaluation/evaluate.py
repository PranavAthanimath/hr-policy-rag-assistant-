# RAG Evaluation Framework
# Evaluates answer accuracy, citation validity, and latency metrics

import json
import time
from dataclasses import dataclass, asdict
from typing import List, Dict, Optional
from statistics import mean, median, quantiles
import httpx


@dataclass
class EvalQuestion:
    """A test question with expected answer patterns and sources."""
    question: str
    expected_keywords: List[str]  # Keywords that should appear in answer
    expected_sources: List[str]  # Document names that should be cited
    should_find_answer: bool = True  # False for "I don't know" test cases
    category: str = "general"


@dataclass
class EvalResult:
    """Result of evaluating a single question."""
    question: str
    answer: str
    sources: List[Dict]
    latency_ms: int
    keyword_score: float  # Percentage of expected keywords found
    source_score: float  # Percentage of expected sources cited
    has_answer: bool  # Whether the system found an answer
    passed: bool  # Overall pass/fail
    error: Optional[str] = None


# Test questions covering all HR policy documents
EVAL_QUESTIONS = [
    # Benefits & Compensation
    EvalQuestion(
        question="What is Tesla's 401k match?",
        expected_keywords=["50%", "6%", "match", "3,000"],
        expected_sources=["benefits_compensation.md"],
        category="benefits"
    ),

    EvalQuestion(
        question="How does the Tesla ESPP work?",
        expected_keywords=["15%", "discount", "stock", "purchase"],
        expected_sources=["benefits_compensation.md"],
        category="benefits"
    ),

    # Time & Attendance
    EvalQuestion(
        question="How many vacation days do I get after 3 years at Tesla?",
        expected_keywords=["20", "days", "PTO"],
        expected_sources=["time_attendance.md"],
        category="time_off"
    ),

    EvalQuestion(
        question="What is the parental leave policy at Tesla?",
        expected_keywords=["16", "weeks", "birth", "parent"],
        expected_sources=["time_attendance.md"],
        category="time_off"
    ),

    # Onboarding
    EvalQuestion(
        question="What happens on my first day at Tesla?",
        expected_keywords=["badge", "laptop", "orientation", "HR"],
        expected_sources=["onboarding_guide.md"],
        category="onboarding"
    ),

    # Performance Management
    EvalQuestion(
        question="How does the OKR process work at Tesla?",
        expected_keywords=["objective", "key result", "quarterly"],
        expected_sources=["performance_management.md"],
        category="performance"
    ),

    # Workplace Safety
    EvalQuestion(
        question="What PPE is required for high-voltage battery areas?",
        expected_keywords=["gloves", "insulated", "eyewear", "boots"],
        expected_sources=["workplace_safety.md"],
        category="safety"
    ),

    # German Language Test
    EvalQuestion(
        question="Was ist der Urlaubsanspruch bei Tesla nach 3 Jahren?",
        expected_keywords=["28", "Tage"],
        expected_sources=["time_attendance_de.md"],
        category="german"
    ),

    # Negative test - should NOT find answer
    EvalQuestion(
        question="What is the company policy on bringing pets to work?",
        expected_keywords=["could not find", "not in the policy"],
        expected_sources=[],
        should_find_answer=False,
        category="negative"
    ),

    # Negative test - unrelated topic
    EvalQuestion(
        question="What is the weather forecast for next week?",
        expected_keywords=["could not find", "not in the policy"],
        expected_sources=[],
        should_find_answer=False,
        category="negative"
    ),
]


class RAGEvaluator:
    """Evaluates RAG system performance."""

    def __init__(self, api_url: str = "http://localhost:8001"):
        self.api_url = api_url
        self.results: List[EvalResult] = []

    def _calculate_keyword_score(self, answer: str, keywords: List[str]) -> float:
        """Calculate percentage of expected keywords found in answer."""
        if not keywords:
            return 1.0
        answer_lower = answer.lower()
        found = sum(1 for kw in keywords if kw.lower() in answer_lower)
        return found / len(keywords)

    def _calculate_source_score(self, sources: List[Dict], expected: List[str]) -> float:
        """Calculate percentage of expected sources cited."""
        if not expected:
            return 1.0  # No sources expected = pass
        cited_docs = {s.get("document", "") for s in sources}
        found = sum(1 for exp in expected if exp in cited_docs)
        return found / len(expected)

    def _check_no_answer(self, answer: str) -> bool:
        """Check if the answer indicates no information found."""
        no_answer_phrases = [
            "could not find",
            "not in the policy",
            "no information",
            "don't have information",
            "cannot find"
        ]
        answer_lower = answer.lower()
        return any(phrase in answer_lower for phrase in no_answer_phrases)

    def evaluate_question(self, eq: EvalQuestion) -> EvalResult:
        """Evaluate a single question against the RAG API."""
        try:
            with httpx.Client(timeout=60.0) as client:
                response = client.post(
                    f"{self.api_url}/ask",
                    json={"question": eq.question}
                )
                response.raise_for_status()
                data = response.json()

            answer = data.get("answer", "")
            sources = data.get("sources", [])
            latency_ms = data.get("latency_ms", 0)

            # Calculate scores
            keyword_score = self._calculate_keyword_score(
                answer, eq.expected_keywords)
            source_score = self._calculate_source_score(
                sources, eq.expected_sources)
            has_answer = not self._check_no_answer(answer)

            # Determine pass/fail
            if eq.should_find_answer:
                # Should find answer: need good keyword and source scores
                passed = keyword_score >= 0.5 and source_score >= 0.5 and has_answer
            else:
                # Should NOT find answer: need the "I don't know" response
                passed = not has_answer

            return EvalResult(
                question=eq.question,
                answer=answer,
                sources=sources,
                latency_ms=latency_ms,
                keyword_score=keyword_score,
                source_score=source_score,
                has_answer=has_answer,
                passed=passed
            )

        except Exception as e:
            return EvalResult(
                question=eq.question,
                answer="",
                sources=[],
                latency_ms=0,
                keyword_score=0.0,
                source_score=0.0,
                has_answer=False,
                passed=False,
                error=str(e)
            )

    def run_evaluation(self, questions: List[EvalQuestion] = None) -> Dict:
        """Run evaluation on all questions and return metrics."""
        if questions is None:
            questions = EVAL_QUESTIONS

        print(f"\n{'='*60}")
        print("RAG Evaluation Framework")
        print(f"{'='*60}")
        print(f"Running {len(questions)} test questions...\n")

        self.results = []

        for i, eq in enumerate(questions, 1):
            print(f"[{i}/{len(questions)}] Testing: {eq.question[:50]}...")
            result = self.evaluate_question(eq)
            self.results.append(result)

            status = "✓ PASS" if result.passed else "✗ FAIL"
            print(f"  {status} | Keywords: {result.keyword_score:.0%} | "
                  f"Sources: {result.source_score:.0%} | Latency: {result.latency_ms}ms")

            if result.error:
                print(f"  Error: {result.error}")

        return self.generate_report()

    def generate_report(self) -> Dict:
        """Generate evaluation report with metrics."""
        if not self.results:
            return {"error": "No results to report"}

        # Overall metrics
        total = len(self.results)
        passed = sum(1 for r in self.results if r.passed)
        failed = total - passed

        # Latency metrics (excluding errors)
        latencies = [r.latency_ms for r in self.results if r.latency_ms > 0]
        if latencies:
            p50 = median(latencies)
            p95 = quantiles(latencies, n=20)[18] if len(
                latencies) >= 20 else max(latencies)
            avg_latency = mean(latencies)
        else:
            p50 = p95 = avg_latency = 0

        # Category breakdown
        categories = {}
        for r in self.results:
            eq = next(
                (q for q in EVAL_QUESTIONS if q.question == r.question), None)
            if eq:
                cat = eq.category
                if cat not in categories:
                    categories[cat] = {"passed": 0, "total": 0}
                categories[cat]["total"] += 1
                if r.passed:
                    categories[cat]["passed"] += 1

        # Score averages
        avg_keyword = mean(r.keyword_score for r in self.results)
        avg_source = mean(r.source_score for r in self.results)

        report = {
            "summary": {
                "total_questions": total,
                "passed": passed,
                "failed": failed,
                "pass_rate": passed / total,
            },
            "accuracy": {
                "avg_keyword_score": avg_keyword,
                "avg_source_score": avg_source,
            },
            "latency": {
                "avg_ms": avg_latency,
                "p50_ms": p50,
                "p95_ms": p95,
                "min_ms": min(latencies) if latencies else 0,
                "max_ms": max(latencies) if latencies else 0,
            },
            "categories": categories,
            "results": [asdict(r) for r in self.results],
        }

        # Print summary
        print(f"\n{'='*60}")
        print("EVALUATION SUMMARY")
        print(f"{'='*60}")
        print(f"Pass Rate: {passed}/{total} ({passed/total:.0%})")
        print(f"Avg Keyword Score: {avg_keyword:.0%}")
        print(f"Avg Source Score: {avg_source:.0%}")
        print(f"\nLatency:")
        print(f"  Average: {avg_latency:.0f}ms")
        print(f"  P50: {p50:.0f}ms")
        print(f"  P95: {p95:.0f}ms")
        print(f"\nBy Category:")
        for cat, stats in categories.items():
            rate = stats['passed'] / stats['total']
            print(f"  {cat}: {stats['passed']}/{stats['total']} ({rate:.0%})")

        return report

    def save_report(self, filepath: str = "results.json"):
        """Save evaluation report to JSON file."""
        report = self.generate_report()
        with open(filepath, 'w') as f:
            json.dump(report, f, indent=2)
        print(f"\nReport saved to: {filepath}")


def main():
    """Run evaluation from command line."""
    evaluator = RAGEvaluator()
    report = evaluator.run_evaluation()
    evaluator.save_report()

    # Return exit code based on pass rate
    pass_rate = report["summary"]["pass_rate"]
    if pass_rate >= 0.8:
        print("\n✓ Evaluation PASSED (≥80% pass rate)")
        return 0
    else:
        print(f"\n✗ Evaluation FAILED ({pass_rate:.0%} < 80%)")
        return 1


if __name__ == "__main__":
    exit(main())
