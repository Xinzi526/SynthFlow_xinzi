import logging
from typing import Any, Dict, List, Mapping, Optional

from collector.base import Collector
from collector.tools import AssetTool, NewsTool, Tool
from context_manager import ConversationContext
from errors import ToolExecutionError
from planner import ExecutionPlan


logger = logging.getLogger(__name__)
logger.addHandler(logging.NullHandler())


class MockCollector(Collector):
    """Execute mock multi-step tool calls and accumulate context."""

    def __init__(self, tools: Optional[Mapping[str, Tool]] = None) -> None:
        default_tools: Dict[str, Tool] = {
            "news": NewsTool(),
            "asset": AssetTool(),
        }
        self.tools = dict(tools or default_tools)

    def collect(
        self,
        query: str,
        plan: ExecutionPlan,
        context: ConversationContext,
    ) -> Dict[str, Any]:
        logger.info("Starting collection for intent=%s query=%r", plan.intent, query)
        accumulated_context: Dict[str, Any] = {
            "query": query,
            "intent": plan.intent,
            "active_query": context.active_query,
            "history_size": len(context.turns),
            "last_intent": context.turns[-1].intent if context.turns else None,
            "recent_history": [
                {
                    "query": turn.query,
                    "answer": turn.answer,
                    "intent": turn.intent,
                }
                for turn in context.turns
            ],
        }
        tool_trace: List[Dict[str, Any]] = []

        for step in plan.steps:
            if step.stage != "collect" or not step.tool_name or not step.step_query:
                continue

            if step.tool_name not in self.tools:
                raise ToolExecutionError(f"Unknown tool configured in plan: {step.tool_name}")

            tool = self.tools[step.tool_name]
            logger.info(
                "Executing collect step=%s tool=%s query=%r",
                step.name,
                step.tool_name,
                step.step_query,
            )
            try:
                result = tool.call(step.step_query, accumulated_context)
            except Exception as exc:
                logger.exception("Collect tool failed at step=%s tool=%s", step.name, step.tool_name)
                raise ToolExecutionError(
                    f"Tool execution failed at step '{step.name}' with tool '{step.tool_name}': {exc}"
                ) from exc
            accumulated_context.update(result)
            tool_trace.append(
                {
                    "step": step.name,
                    "tool": step.tool_name,
                    "query": step.step_query,
                    "result_keys": sorted(result.keys()),
                }
            )

        logger.info(
            "Completed collection with tools_used=%s history_size=%s",
            [entry["tool"] for entry in tool_trace],
            len(context.turns),
        )
        return {
            "query": query,
            "intent": plan.intent,
            "plan_steps": [step.name for step in plan.steps],
            "tools_used": [entry["tool"] for entry in tool_trace],
            "tool_trace": tool_trace,
            "context_summary": {
                "active_query": context.active_query,
                "history_size": len(context.turns),
                "last_intent": context.turns[-1].intent if context.turns else None,
                "recent_history": [
                    {
                        "query": turn.query,
                        "answer": turn.answer,
                        "intent": turn.intent,
                    }
                    for turn in context.turns
                ],
            },
            "news": accumulated_context.get("news", {}),
            "assets": accumulated_context.get("assets", []),
            "asset_view": accumulated_context.get("asset_view", {}),
            "accumulated_context": accumulated_context,
            "notes": [
                "collector executes mock multi-step tool calls",
                "no external tools or APIs are used",
            ],
        }
