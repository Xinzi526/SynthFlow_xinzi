from abc import ABC, abstractmethod
from typing import Any, Dict

from context_manager import ConversationContext
from planner import ExecutionPlan


class Collector(ABC):
    """Abstract collector interface for future data gathering modules."""

    @abstractmethod
    def collect(
        self,
        query: str,
        plan: ExecutionPlan,
        context: ConversationContext,
    ) -> Dict[str, Any]:
        """Return structured supporting data for the generator."""
