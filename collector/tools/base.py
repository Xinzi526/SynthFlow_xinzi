from abc import ABC, abstractmethod
from typing import Any, Dict


class Tool(ABC):
    """Base interface for Stage 3 mock collection tools."""

    @abstractmethod
    def call(self, query: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Return structured data and optionally extend the shared context."""
