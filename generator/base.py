from abc import ABC, abstractmethod
from typing import Any, Mapping

from context_manager import ConversationContext
from intent_classifier import Intent
from planner import ExecutionPlan
from generator.schema import SFTSample


class Generator(ABC):
    """Abstract generator interface for structured SFT sample generation."""

    @abstractmethod
    def generate(
        self,
        query: str,
        intent: Intent,
        plan: ExecutionPlan,
        collected_data: Mapping[str, Any],
        context: ConversationContext,
    ) -> SFTSample:
        """Produce a structured SFT sample from the query, plan, and collected data."""
