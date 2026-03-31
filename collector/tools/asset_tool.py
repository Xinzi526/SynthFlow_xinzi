from typing import Any, Dict, List

from collector.tools.base import Tool


class AssetTool(Tool):
    """Return deterministic mock asset candidates using accumulated context."""

    def call(self, query: str, context: Dict[str, Any]) -> Dict[str, Any]:
        news = context.get("news", {})
        themes = news.get("themes", [])
        sentiment = news.get("sentiment", "neutral")
        last_intent = context.get("last_intent")

        assets = self._build_assets(
            query=query,
            sentiment=sentiment,
            themes=themes,
            last_intent=last_intent,
        )
        return {
            "assets": assets,
            "asset_view": {
                "selection_basis": "mock_asset_tool",
                "sentiment_used": sentiment,
                "themes_used": themes,
                "last_intent_used": last_intent,
            },
        }

    def _build_assets(
        self,
        query: str,
        sentiment: str,
        themes: List[str],
        last_intent: Any,
    ) -> List[Dict[str, str]]:
        lowered_query = query.lower()

        if (
            "投资组合" in lowered_query
            or "配置" in lowered_query
            or "建议" in lowered_query
            or last_intent == "decision"
        ):
            return [
                {
                    "asset": "沪深300ETF",
                    "role": "core_equity",
                    "rationale": "用作核心权益仓位，兼顾流动性和分散度。",
                },
                {
                    "asset": "国债ETF",
                    "role": "stability",
                    "rationale": "在稳健配置主题下提供波动缓冲。",
                },
                {
                    "asset": "黄金ETF",
                    "role": "hedge",
                    "rationale": "结合避险主题补充风险对冲属性。",
                },
            ]

        if sentiment == "cautious" or "防御板块" in themes or last_intent == "info":
            return [
                {
                    "asset": "高股息ETF",
                    "role": "defensive_equity",
                    "rationale": "在谨慎情绪下提供相对稳健的权益暴露。",
                },
                {
                    "asset": "国债ETF",
                    "role": "defensive_fixed_income",
                    "rationale": "在市场波动阶段增强组合稳定性。",
                },
                {
                    "asset": "黄金ETF",
                    "role": "defensive_hedge",
                    "rationale": "补充避险属性，提升组合的抗波动能力。",
                },
            ]

        return [
            {
                "asset": "宽基ETF",
                "role": "market_beta",
                "rationale": "用于表达对整体市场的基础观察。",
            }
        ]
