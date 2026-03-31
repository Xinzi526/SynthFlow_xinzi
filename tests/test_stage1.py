import unittest

from context_manager import ContextManager
from intent_classifier import IntentClassifier
from planner import Planner
from pipeline import PipelineResult, SynthFlowPipeline


class TestSynthFlowStage1(unittest.TestCase):
    def setUp(self) -> None:
        self.pipeline = SynthFlowPipeline()

    def test_chat_query_routes_to_chat(self) -> None:
        result = self.pipeline.run("你是谁？")
        self.assertEqual(result.intent, "chat")
        self.assertTrue(result.answer)

    def test_info_query_routes_to_info(self) -> None:
        result = self.pipeline.run("A股今天走势如何？")
        self.assertEqual(result.intent, "info")
        self.assertIn("模拟市场摘要", result.answer)
        self.assertIn("mock", result.answer.lower())

    def test_decision_query_routes_to_decision(self) -> None:
        result = self.pipeline.run("给我一个稳健投资组合建议")
        self.assertEqual(result.intent, "decision")
        self.assertIn("配置", result.answer)
        self.assertIn("风险提示", result.answer)

    def test_empty_query_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            self.pipeline.run("   ")

    def test_pipeline_run_returns_complete_result(self) -> None:
        result = self.pipeline.run("A股今天走势如何？")
        self.assertIsInstance(result, PipelineResult)
        self.assertEqual(result.query, "A股今天走势如何？")
        self.assertEqual(result.complexity, "L1")
        self.assertTrue(result.answer)
        self.assertIn("instruction", result.sample)
        self.assertIn("meta", result.sample)
        self.assertIn("status", result.evaluation)
        self.assertIn("collect", result.evaluation)

    def test_intent_classifier_exposes_rule_metadata(self) -> None:
        classifier = IntentClassifier()
        result = classifier.classify("给我一个稳健投资组合建议")
        self.assertEqual(result.intent, "decision")
        self.assertEqual(result.matched_rule, "decision_keywords")

    def test_planner_returns_structured_steps(self) -> None:
        classifier = IntentClassifier()
        planner = Planner()
        context_manager = ContextManager()
        context = context_manager.initialize("A股今天走势如何？")
        plan = planner.create_plan(
            query="A股今天走势如何？",
            classification=classifier.classify("A股今天走势如何？"),
            context=context_manager.snapshot(context),
        )
        self.assertEqual(plan.intent, "info")
        self.assertGreaterEqual(len(plan.steps), 2)
        self.assertTrue(all(step.name for step in plan.steps))

    def test_pipeline_stores_stage2_artifacts(self) -> None:
        self.pipeline.run("A股今天走势如何？")
        self.assertIsNotNone(self.pipeline.last_plan)
        self.assertIsNotNone(self.pipeline.last_collected_data)
        self.assertIsNotNone(self.pipeline.last_generated_sample)
        self.assertIsNotNone(self.pipeline.last_evaluation)
        self.assertEqual(self.pipeline.last_evaluation.status, "passed")


if __name__ == "__main__":
    unittest.main()
