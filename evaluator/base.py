from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, Literal, Mapping

from intent_classifier import Intent


EvaluationStatus = Literal["passed", "needs_review"]
JudgeVerdict = Literal["approve", "revise"]


@dataclass(frozen=True)
class MetricResult:
    score: float
    passed: bool
    rationale: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "score": self.score,
            "passed": self.passed,
            "rationale": self.rationale,
        }


@dataclass(frozen=True)
class SectionEvaluation:
    name: str
    metrics: Dict[str, MetricResult]
    average_score: float
    passed: bool

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "average_score": self.average_score,
            "passed": self.passed,
            "metrics": {
                metric_name: metric.to_dict()
                for metric_name, metric in self.metrics.items()
            },
        }


@dataclass(frozen=True)
class MockLLMJudgeResult:
    score: float
    verdict: JudgeVerdict
    rationale: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "score": self.score,
            "verdict": self.verdict,
            "rationale": self.rationale,
        }


@dataclass(frozen=True)
class EvaluationResult:
    status: EvaluationStatus
    summary: str
    collect: SectionEvaluation
    generate: SectionEvaluation
    end_to_end: SectionEvaluation
    llm_judge: MockLLMJudgeResult

    def to_dict(self) -> Dict[str, Any]:
        return {
            "status": self.status,
            "summary": self.summary,
            "collect": self.collect.to_dict(),
            "generate": self.generate.to_dict(),
            "end_to_end": self.end_to_end.to_dict(),
            "llm_judge": self.llm_judge.to_dict(),
        }


class Evaluator(ABC):
    """Abstract evaluator interface for answer quality checks."""

    @abstractmethod
    def evaluate(
        self,
        query: str,
        answer: str,
        intent: Intent,
        collected_data: Mapping[str, Any],
        sample: Mapping[str, Any],
    ) -> EvaluationResult:
        """Evaluate the generated answer."""
