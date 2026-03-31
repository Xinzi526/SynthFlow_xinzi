from dataclasses import dataclass
from typing import Literal


Intent = Literal["chat", "info", "decision"]
Complexity = Literal["L1"]


@dataclass(frozen=True)
class IntentResult:
    intent: Intent
    complexity: Complexity
    matched_rule: str


class IntentClassifier:
    """Classify the user query with lightweight, deterministic rules."""

    _DECISION_KEYWORDS = (
        "投资组合",
        "配置",
        "买什么",
        "建议",
        "portfolio",
        "allocation",
    )
    _INFO_KEYWORDS = (
        "走势",
        "新闻",
        "市场",
        "行情",
        "why",
        "impact",
        "分析",
        "影响",
        "为什么",
    )

    def classify(self, query: str) -> IntentResult:
        normalized_query = query.strip()
        if not normalized_query:
            raise ValueError("Query must not be empty.")

        lowered_query = normalized_query.lower()

        if any(keyword in lowered_query for keyword in self._DECISION_KEYWORDS):
            return IntentResult(
                intent="decision",
                complexity="L1",
                matched_rule="decision_keywords",
            )

        if any(keyword in lowered_query for keyword in self._INFO_KEYWORDS):
            return IntentResult(
                intent="info",
                complexity="L1",
                matched_rule="info_keywords",
            )

        return IntentResult(
            intent="chat",
            complexity="L1",
            matched_rule="default_chat",
        )
