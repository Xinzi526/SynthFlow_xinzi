import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Literal, Optional

from errors import QueryValidationError
from intent_classifier import Intent


ContextStrategy = Literal["retain", "append", "prune"]
logger = logging.getLogger(__name__)
logger.addHandler(logging.NullHandler())


@dataclass(frozen=True)
class ConversationTurn:
    query: str
    answer: str
    intent: Intent


@dataclass
class ConversationContext:
    active_query: str
    turns: List[ConversationTurn] = field(default_factory=list)
    last_strategy: ContextStrategy = "retain"
    last_reason: str = "initialized"
    max_turns: int = 4


class ContextManager:
    """Manage multi-turn context with retain, append, and prune behavior."""

    _RESET_MARKERS = (
        "另外一个问题",
        "新问题",
        "换个话题",
        "重新开始",
        "forget previous",
    )
    _REWRITE_MARKERS = (
        "改成",
        "换成",
        "调整",
        "重新",
        "再保守",
        "更保守",
        "更激进",
        "不要",
        "减少",
        "增加",
    )
    _FOLLOW_UP_MARKERS = (
        "继续",
        "然后",
        "那",
        "那么",
        "这个",
        "上面",
        "基于上面",
        "补充",
        "顺便",
        "风险呢",
        "收益呢",
        "为什么",
        "再",
    )

    def __init__(self, max_turns: int = 4) -> None:
        self.max_turns = max_turns

    def initialize(self, query: str) -> ConversationContext:
        normalized_query = query.strip()
        if not normalized_query:
            raise QueryValidationError("Query must not be empty.")
        return ConversationContext(
            active_query=normalized_query,
            max_turns=self.max_turns,
        )

    def prepare_turn(
        self,
        context: Optional[ConversationContext],
        query: str,
    ) -> ConversationContext:
        normalized_query = query.strip()
        if not normalized_query:
            raise QueryValidationError("Query must not be empty.")

        if context is None:
            context = self.initialize(normalized_query)
            context.last_strategy = "retain"
            context.last_reason = "new_session"
            logger.info("Started new conversation session for query=%r", normalized_query)
            return context

        if self._is_reset_request(normalized_query):
            pruned_count = self.prune(context, keep_last=0, reason="explicit_topic_reset")
            context.last_strategy = "prune"
            context.last_reason = f"explicit_topic_reset:{pruned_count}"
        elif self._is_rewrite_request(normalized_query):
            pruned_count = self.prune(context, keep_last=1, reason="rewrite_keep_latest")
            context.last_strategy = "prune"
            context.last_reason = f"rewrite_keep_latest:{pruned_count}"
        else:
            self.retain(context, reason="follow_up_or_same_topic")

        context.active_query = normalized_query
        logger.info(
            "Prepared turn with strategy=%s history_size=%s query=%r",
            context.last_strategy,
            len(context.turns),
            normalized_query,
        )
        return context

    def resolve_intent(
        self,
        context: ConversationContext,
        query: str,
        classified_intent: Intent,
    ) -> tuple[Intent, bool]:
        normalized_query = query.strip()
        if not context.turns or self._is_reset_request(normalized_query):
            return classified_intent, False

        previous_intent = context.turns[-1].intent
        if previous_intent == "chat":
            return classified_intent, False

        if self._is_rewrite_request(normalized_query):
            return previous_intent, True

        if self._is_follow_up_request(normalized_query) and classified_intent == "chat":
            return previous_intent, True

        return classified_intent, False

    def retain(
        self,
        context: ConversationContext,
        reason: str = "retain_context",
    ) -> ConversationContext:
        context.last_strategy = "retain"
        context.last_reason = reason
        logger.debug("Retaining context with history_size=%s reason=%s", len(context.turns), reason)
        return context

    def append_turn(
        self,
        context: ConversationContext,
        query: str,
        answer: str,
        intent: Intent = "chat",
    ) -> ConversationContext:
        context.active_query = query.strip()
        context.turns.append(
            ConversationTurn(
                query=query.strip(),
                answer=answer,
                intent=intent,
            )
        )
        context.last_strategy = "append"
        context.last_reason = "turn_appended"
        self._prune_to_window(context)
        logger.info(
            "Appended turn intent=%s history_size=%s query=%r",
            intent,
            len(context.turns),
            query.strip(),
        )
        return context

    def prune(
        self,
        context: ConversationContext,
        keep_last: int,
        reason: str = "manual_prune",
    ) -> int:
        removed_count = max(0, len(context.turns) - keep_last)
        if removed_count == 0:
            return 0

        context.turns = context.turns[-keep_last:] if keep_last > 0 else []
        context.last_strategy = "prune"
        context.last_reason = reason
        logger.info(
            "Pruned context removed_count=%s keep_last=%s reason=%s",
            removed_count,
            keep_last,
            reason,
        )
        return removed_count

    def snapshot(self, context: ConversationContext) -> Dict[str, Any]:
        return {
            "active_query": context.active_query,
            "history_size": len(context.turns),
            "history_window_size": context.max_turns,
            "last_intent": context.turns[-1].intent if context.turns else None,
            "context_strategy": context.last_strategy,
            "context_reason": context.last_reason,
            "history": [
                {
                    "query": turn.query,
                    "answer": turn.answer,
                    "intent": turn.intent,
                }
                for turn in context.turns
            ],
        }

    def _prune_to_window(self, context: ConversationContext) -> None:
        if len(context.turns) <= context.max_turns:
            return
        self.prune(context, keep_last=context.max_turns, reason="window_limit")
        context.last_strategy = "append"
        context.last_reason = "turn_appended_with_window_prune"

    def _is_reset_request(self, query: str) -> bool:
        lowered_query = query.lower()
        return any(marker in lowered_query for marker in self._RESET_MARKERS)

    def _is_rewrite_request(self, query: str) -> bool:
        lowered_query = query.lower()
        return any(marker in lowered_query for marker in self._REWRITE_MARKERS)

    def _is_follow_up_request(self, query: str) -> bool:
        lowered_query = query.lower()
        return any(marker in lowered_query for marker in self._FOLLOW_UP_MARKERS)
