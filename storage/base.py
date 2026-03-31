from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, Mapping


@dataclass(frozen=True)
class StorageWriteResult:
    session_id: str
    record_id: str
    runs_path: str
    session_path: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "session_id": self.session_id,
            "record_id": self.record_id,
            "runs_path": self.runs_path,
            "session_path": self.session_path,
        }


class Storage(ABC):
    """Abstract persistence interface for run artifacts and session snapshots."""

    @abstractmethod
    def persist_run(
        self,
        record: Mapping[str, Any],
        session_snapshot: Mapping[str, Any],
    ) -> StorageWriteResult:
        """Persist a run record and the latest session snapshot."""
