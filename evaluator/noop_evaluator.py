from typing import Any, Mapping

from evaluator.base import (
    EvaluationResult,
    Evaluator,
    MetricResult,
    MockLLMJudgeResult,
    SectionEvaluation,
)
from intent_classifier import Intent


class NoOpEvaluator(Evaluator):
    """Placeholder evaluator used to keep the pipeline modular."""

    def evaluate(
        self,
        query: str,
        answer: str,
        intent: Intent,
        collected_data: Mapping[str, Any],
        sample: Mapping[str, Any],
    ) -> EvaluationResult:
        neutral_metric = MetricResult(
            score=0.5,
            passed=False,
            rationale="No-op evaluator does not apply any real scoring logic.",
        )
        section = SectionEvaluation(
            name="noop",
            metrics={"placeholder": neutral_metric},
            average_score=0.5,
            passed=False,
        )
        return EvaluationResult(
            status="needs_review",
            summary="No-op evaluator placeholder; no scoring logic has been applied.",
            collect=section,
            generate=section,
            end_to_end=section,
            llm_judge=MockLLMJudgeResult(
                score=0.5,
                verdict="revise",
                rationale="No-op evaluator cannot approve a sample.",
            ),
        )
