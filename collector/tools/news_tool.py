from typing import Any, Dict, List

from collector.tools.base import Tool


class NewsTool(Tool):
    """Return deterministic mock news signals for a query."""

    def call(self, query: str, context: Dict[str, Any]) -> Dict[str, Any]:
        headlines, themes, sentiment = self._build_news_payload(query, context)
        return {
            "news": {
                "headlines": headlines,
                "themes": themes,
                "sentiment": sentiment,
                "source": "mock_news_tool",
            }
        }

    def _build_news_payload(
        self,
        query: str,
        context: Dict[str, Any],
    ) -> tuple[List[str], List[str], str]:
        lowered_query = query.lower()
        last_intent = context.get("last_intent")

        if "a股" in lowered_query or "市场" in lowered_query or "行情" in lowered_query:
            return (
                [
                    "模拟新闻：A股主要指数窄幅震荡，资金更偏向防御性板块。",
                    "模拟新闻：宏观流动性预期平稳，市场关注盈利修复节奏。",
                ],
                ["市场波动", "防御板块", "流动性"],
                "cautious",
            )

        if "投资组合" in lowered_query or "配置" in lowered_query or "建议" in lowered_query:
            return (
                [
                    "模拟新闻：机构观点偏向均衡配置，强调股债搭配与风险分散。",
                    "模拟新闻：避险资产需求温和上升，黄金与债券关注度提升。",
                ],
                ["稳健配置", "风险分散", "避险需求"],
                "balanced",
            )

        if last_intent == "decision":
            return (
                [
                    "模拟新闻：延续上一轮配置讨论，市场更偏向均衡与稳健风格。",
                    "模拟新闻：防御资产仍然具备配置价值，组合调整以风险控制为主。",
                ],
                ["稳健配置", "组合调整", "风险控制"],
                "balanced",
            )

        if last_intent == "info":
            return (
                [
                    "模拟新闻：延续上一轮市场讨论，资金仍聚焦于防御性资产。",
                    "模拟新闻：短线波动尚未完全消退，市场仍关注基本面修复节奏。",
                ],
                ["市场延续", "防御板块", "波动管理"],
                "cautious",
            )

        return (
            [
                "模拟新闻：整体市场缺乏明确主线，投资者情绪相对平稳。",
                "模拟新闻：短期事件驱动有限，资产价格以区间波动为主。",
            ],
            ["情绪平稳", "区间波动"],
            "neutral",
        )
