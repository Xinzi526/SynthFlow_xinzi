import logging
from dataclasses import dataclass
from typing import Any, Dict, Optional

from collector import Collector, MockCollector
from context_manager import ContextManager, ConversationContext
from evaluator import EvaluationResult, Evaluator, Stage5Evaluator
from errors import EvaluationError, GenerationError, PipelineExecutionError, QueryValidationError, SynthFlowError
from generator import Generator, SimpleGenerator
from intent_classifier import Complexity, Intent, IntentClassifier, IntentResult
from planner import ExecutionPlan, Planner


logger = logging.getLogger(__name__)
logger.addHandler(logging.NullHandler())


@dataclass(frozen=True)
class PipelineResult:
    query: str
    intent: Intent
    complexity: Complexity
    answer: str
    sample: Dict[str, Any]
    evaluation: Dict[str, Any]


class SynthFlowPipeline:
    """Modular multi-turn pipeline with structured sample generation."""

    def __init__(
        self,
        classifier: Optional[IntentClassifier] = None,
        planner: Optional[Planner] = None,
        collector: Optional[Collector] = None,
        generator: Optional[Generator] = None,
        evaluator: Optional[Evaluator] = None,
        context_manager: Optional[ContextManager] = None,
    ) -> None:
        self.classifier = classifier or IntentClassifier()
        self.planner = planner or Planner()
        self.collector = collector or MockCollector()
        self.generator = generator or SimpleGenerator()
        self.evaluator = evaluator or Stage5Evaluator()
        self.context_manager = context_manager or ContextManager()
        self.session_context: Optional[ConversationContext] = None
        self.last_plan: Optional[ExecutionPlan] = None
        self.last_collected_data: Optional[Dict[str, Any]] = None
        self.last_generated_sample: Optional[Dict[str, Any]] = None
        self.last_evaluation: Optional[EvaluationResult] = None
        self.last_context_snapshot: Optional[Dict[str, Any]] = None

    def run(self, query: str) -> PipelineResult:
        normalized_query = query.strip()
        if not normalized_query:
            raise QueryValidationError("Query must not be empty.")

        logger.info("Pipeline run started query=%r", normalized_query)

        try:
            context = self.context_manager.prepare_turn(self.session_context, normalized_query)
            self.session_context = context

            base_classification = self.classifier.classify(normalized_query)
            classification = self._resolve_classification(
                query=normalized_query,
                context=context,
                base_classification=base_classification,
            )
            logger.info(
                "Intent resolved intent=%s matched_rule=%s history_size=%s",
                classification.intent,
                classification.matched_rule,
                len(context.turns),
            )

            context_snapshot = self.context_manager.snapshot(context)
            plan = self.planner.create_plan(normalized_query, classification, context_snapshot)
            collected_data = self.collector.collect(normalized_query, plan, context)

            try:
                sample = self.generator.generate(
                    query=normalized_query,
                    intent=classification.intent,
                    plan=plan,
                    collected_data=collected_data,
                    context=context,
                )
                answer = sample.answer_text
            except Exception as exc:
                logger.exception("Generation failed for query=%r", normalized_query)
                raise GenerationError(f"Generation failed: {exc}") from exc

            try:
                evaluation = self.evaluator.evaluate(
                    query=normalized_query,
                    answer=answer,
                    intent=classification.intent,
                    collected_data=collected_data,
                    sample=sample.to_dict(),
                )
            except Exception as exc:
                logger.exception("Evaluation failed for query=%r", normalized_query)
                raise EvaluationError(f"Evaluation failed: {exc}") from exc

            self.context_manager.append_turn(
                context=context,
                query=normalized_query,
                answer=answer,
                intent=classification.intent,
            )
            self.last_plan = plan
            self.last_collected_data = dict(collected_data)
            self.last_generated_sample = sample.to_dict()
            self.last_evaluation = evaluation
            self.last_context_snapshot = context_snapshot
        except QueryValidationError:
            logger.warning("Rejected empty query")
            raise
        except SynthFlowError:
            raise
        except Exception as exc:
            logger.exception("Pipeline failed unexpectedly for query=%r", normalized_query)
            raise PipelineExecutionError(f"Pipeline execution failed: {exc}") from exc

        logger.info(
            "Pipeline run completed intent=%s evaluation_status=%s",
            classification.intent,
            evaluation.status,
        )

        return PipelineResult(
            query=normalized_query,
            intent=classification.intent,
            complexity=classification.complexity,
            answer=answer,
            sample=sample.to_dict(),
            evaluation=evaluation.to_dict(),
        )

    def reset_session(self) -> None:
        logger.info("Resetting active pipeline session")
        self.session_context = None
        self.last_context_snapshot = None

    def _resolve_classification(
        self,
        query: str,
        context: ConversationContext,
        base_classification: IntentResult,
    ) -> IntentResult:
        resolved_intent, inherited = self.context_manager.resolve_intent(
            context=context,
            query=query,
            classified_intent=base_classification.intent,
        )
        if not inherited:
            return base_classification

        return IntentResult(
            intent=resolved_intent,
            complexity=base_classification.complexity,
            matched_rule=f"context_inherit:{base_classification.matched_rule}",
        )
