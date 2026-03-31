import unittest

from collector import MockCollector
from errors import PipelineExecutionError, QueryValidationError
from pipeline import SynthFlowPipeline


class FailingTool:
    def call(self, query: str, context: dict) -> dict:
        raise RuntimeError("mock tool failure")


class TestSynthFlowStage7Stability(unittest.TestCase):
    def test_empty_query_raises_query_validation_error(self) -> None:
        pipeline = SynthFlowPipeline()
        with self.assertRaises(QueryValidationError):
            pipeline.run("   ")

    def test_pipeline_emits_logs_for_successful_run(self) -> None:
        pipeline = SynthFlowPipeline()
        with self.assertLogs("pipeline", level="INFO") as captured_logs:
            pipeline.run("A股今天走势如何？")

        joined_logs = "\n".join(captured_logs.output)
        self.assertIn("Pipeline run started", joined_logs)
        self.assertIn("Pipeline run completed", joined_logs)

    def test_pipeline_surfaces_collect_failures_cleanly(self) -> None:
        collector = MockCollector(tools={"news": FailingTool(), "asset": FailingTool()})
        pipeline = SynthFlowPipeline(collector=collector)

        with self.assertRaises(PipelineExecutionError) as context:
            pipeline.run("给我一个稳健投资组合建议")

        self.assertIn("Tool execution failed", str(context.exception))


if __name__ == "__main__":
    unittest.main()
