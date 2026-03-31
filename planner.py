from dataclasses import dataclass
from typing import Any, List, Mapping, Optional

from intent_classifier import IntentResult


@dataclass(frozen=True)
class PlanStep:
    name: str
    description: str
    stage: str
    tool_name: Optional[str] = None
    step_query: Optional[str] = None


@dataclass(frozen=True)
class ExecutionPlan:
    intent: str
    complexity: str
    steps: List[PlanStep]


class Planner:
    """Build a simple execution plan with lightweight multi-step collection."""

    def create_plan(
        self,
        query: str,
        classification: IntentResult,
        context: Mapping[str, Any],
    ) -> ExecutionPlan:
        base_step = PlanStep(
            name="understand_query",
            description="Normalize the request and keep the active query available to downstream modules.",
            stage="prepare",
        )

        collect_steps = self._build_collect_steps(query, classification.intent)
        response_step = self._build_response_step(classification.intent)

        context_step = PlanStep(
            name="preserve_context_shape",
            description=f"Keep the current conversation structure stable; history_size={context['history_size']}.",
            stage="context",
        )

        return ExecutionPlan(
            intent=classification.intent,
            complexity=classification.complexity,
            steps=[base_step] + collect_steps + [response_step, context_step],
        )

    def _build_collect_steps(self, query: str, intent: str) -> List[PlanStep]:
        if intent == "chat":
            return []

        news_query = f"提取与问题相关的模拟新闻线索：{query}"
        asset_query = f"基于当前问题和已有上下文给出模拟标的线索：{query}"

        return [
            PlanStep(
                name="collect_news_context",
                description="Use the mock news tool to gather related market context.",
                stage="collect",
                tool_name="news",
                step_query=news_query,
            ),
            PlanStep(
                name="collect_asset_candidates",
                description="Use the mock asset tool to identify candidate assets after news collection.",
                stage="collect",
                tool_name="asset",
                step_query=asset_query,
            ),
        ]

    def _build_response_step(self, intent: str) -> PlanStep:
        if intent == "decision":
            return PlanStep(
                name="draft_mock_portfolio",
                description="Generate a deterministic mock allocation response with assets, weights, and risk reminder.",
                stage="generate",
            )

        if intent == "info":
            return PlanStep(
                name="draft_mock_market_summary",
                description="Generate a deterministic mock market summary from collected mock context.",
                stage="generate",
            )

        return PlanStep(
            name="draft_chat_reply",
            description="Generate a friendly introduction to the Stage 3 prototype.",
            stage="generate",
        )
