import unittest

from context_manager import ContextManager
from pipeline import SynthFlowPipeline


class TestSynthFlowStage6MultiTurn(unittest.TestCase):
    def test_context_manager_retains_and_prunes_for_rewrite(self) -> None:
        manager = ContextManager(max_turns=4)
        context = manager.initialize("给我一个稳健投资组合建议")
        manager.append_turn(
            context=context,
            query="给我一个稳健投资组合建议",
            answer="第一轮答案",
            intent="decision",
        )

        context = manager.prepare_turn(context, "再保守一点")
        snapshot = manager.snapshot(context)

        self.assertEqual(snapshot["history_size"], 1)
        self.assertEqual(snapshot["last_intent"], "decision")
        self.assertEqual(snapshot["context_strategy"], "prune")

    def test_context_manager_prunes_history_window(self) -> None:
        manager = ContextManager(max_turns=2)
        context = manager.initialize("第一轮")
        manager.append_turn(context, "第一轮", "答案1", intent="info")
        manager.append_turn(context, "第二轮", "答案2", intent="info")
        manager.append_turn(context, "第三轮", "答案3", intent="decision")

        snapshot = manager.snapshot(context)

        self.assertEqual(snapshot["history_size"], 2)
        self.assertEqual(snapshot["history"][0]["query"], "第二轮")
        self.assertEqual(snapshot["history"][1]["query"], "第三轮")

    def test_pipeline_uses_previous_context_for_follow_up_decision(self) -> None:
        pipeline = SynthFlowPipeline()
        first_result = pipeline.run("给我一个稳健投资组合建议")
        second_result = pipeline.run("再保守一点")

        self.assertEqual(first_result.intent, "decision")
        self.assertEqual(second_result.intent, "decision")
        self.assertEqual(second_result.sample["input"]["context"]["history_size"], 1)
        self.assertEqual(second_result.sample["input"]["context"]["last_intent"], "decision")
        self.assertIn("前 1 轮对话上下文", second_result.answer)
        self.assertEqual(second_result.sample["output"]["risk_profile"], "保守")
        self.assertEqual(second_result.sample["output"]["weights"]["沪深300ETF"], 0.3)
        self.assertEqual(second_result.sample["output"]["weights"]["国债ETF"], 0.45)
        self.assertEqual(
            second_result.sample["input"]["collected_data"]["context_summary"]["history_size"],
            1,
        )

    def test_pipeline_resets_context_for_new_topic(self) -> None:
        pipeline = SynthFlowPipeline()
        pipeline.run("给我一个稳健投资组合建议")
        result = pipeline.run("另外一个问题：你是谁？")

        self.assertEqual(result.intent, "chat")
        self.assertEqual(result.sample["input"]["context"]["history_size"], 0)
        self.assertEqual(result.sample["input"]["context"]["context_strategy"], "prune")


if __name__ == "__main__":
    unittest.main()
