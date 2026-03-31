import json
from pathlib import Path
from typing import Any, Mapping

from errors import StorageError
from storage.base import Storage, StorageWriteResult


class JSONLStorage(Storage):
    """Persist runs as JSONL and the latest session state as JSON."""

    def __init__(self, base_dir: str = "artifacts") -> None:
        self.base_dir = Path(base_dir)

    def persist_run(
        self,
        record: Mapping[str, Any],
        session_snapshot: Mapping[str, Any],
    ) -> StorageWriteResult:
        session_id = self._read_required_str(record, "session_id")
        record_id = self._read_required_str(record, "record_id")

        runs_path = self.base_dir / "runs.jsonl"
        sessions_dir = self.base_dir / "sessions"
        session_path = sessions_dir / f"{session_id}.json"

        try:
            self.base_dir.mkdir(parents=True, exist_ok=True)
            sessions_dir.mkdir(parents=True, exist_ok=True)

            with runs_path.open("a", encoding="utf-8") as output_file:
                json.dump(dict(record), output_file, ensure_ascii=False)
                output_file.write("\n")

            session_payload = {
                "session_id": session_id,
                "last_record_id": record_id,
                "updated_at_utc": record.get("timestamp_utc"),
                **dict(session_snapshot),
            }
            with session_path.open("w", encoding="utf-8") as output_file:
                json.dump(session_payload, output_file, ensure_ascii=False, indent=2)
        except (OSError, TypeError, ValueError) as exc:
            raise StorageError(f"Failed to persist run artifacts: {exc}") from exc

        return StorageWriteResult(
            session_id=session_id,
            record_id=record_id,
            runs_path=str(runs_path),
            session_path=str(session_path),
        )

    def _read_required_str(self, payload: Mapping[str, Any], key: str) -> str:
        value = payload.get(key, "")
        if not isinstance(value, str) or not value.strip():
            raise StorageError(f"Missing required storage field: {key}")
        return value.strip()
