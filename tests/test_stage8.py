import json
import tempfile
import unittest
from pathlib import Path

from errors import PipelineExecutionError
from pipeline import SynthFlowPipeline
from storage import JSONLStorage


class FailingStorage:
    def persist_run(self, record: dict, session_snapshot: dict) -> dict:
        raise RuntimeError("disk is unavailable")


class TestSynthFlowStage8Persistence(unittest.TestCase):
    def test_pipeline_persists_run_artifacts_and_session_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            pipeline = SynthFlowPipeline(storage=JSONLStorage(temp_dir))
            result = pipeline.run("A股今天走势如何？")

            runs_path = Path(temp_dir) / "runs.jsonl"
            session_path = Path(result.persistence["session_path"])

            self.assertTrue(runs_path.exists())
            self.assertTrue(session_path.exists())
            self.assertEqual(result.persistence["runs_path"], str(runs_path))

            records = [
                json.loads(line)
                for line in runs_path.read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0]["query"], "A股今天走势如何？")
            self.assertEqual(records[0]["evaluation"]["status"], "passed")
            self.assertEqual(records[0]["context"]["history_size"], 1)

            session_payload = json.loads(session_path.read_text(encoding="utf-8"))
            self.assertEqual(session_payload["session_id"], result.persistence["session_id"])
            self.assertEqual(session_payload["history_size"], 1)
            self.assertEqual(session_payload["history"][0]["query"], "A股今天走势如何？")

    def test_multi_turn_session_reuses_same_session_id_and_appends_records(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            pipeline = SynthFlowPipeline(storage=JSONLStorage(temp_dir))
            first_result = pipeline.run("给我一个稳健投资组合建议")
            second_result = pipeline.run("再保守一点")

            runs_path = Path(temp_dir) / "runs.jsonl"
            records = [
                json.loads(line)
                for line in runs_path.read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]

            self.assertEqual(len(records), 2)
            self.assertEqual(first_result.persistence["session_id"], second_result.persistence["session_id"])
            self.assertEqual(records[0]["turn_index"], 1)
            self.assertEqual(records[1]["turn_index"], 2)
            self.assertEqual(records[1]["context"]["history_size"], 2)

    def test_pipeline_surfaces_storage_failures_cleanly(self) -> None:
        pipeline = SynthFlowPipeline(storage=FailingStorage())

        with self.assertRaises(PipelineExecutionError) as context:
            pipeline.run("给我一个稳健投资组合建议")

        self.assertIn("Persistence failed", str(context.exception))


if __name__ == "__main__":
    unittest.main()
