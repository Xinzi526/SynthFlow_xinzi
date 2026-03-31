import unittest

from evaluator import Stage5Evaluator
from pipeline import SynthFlowPipeline


class TestSynthFlowStage5EvaluateLayer(unittest.TestCase):
    def setUp(self) -> None:
        self.pipeline = SynthFlowPipeline()
        self.evaluator = Stage5Evaluator()

    def test_info_query_returns_all_evaluation_sections(self) -> None:
        result = self.pipeline.run("A股今天走势如何？")
        evaluation = result.evaluation

        self.assertEqual(evaluation["status"], "passed")
        self.assertIn("collect", evaluation)
        self.assertIn("generate", evaluation)
        self.assertIn("end_to_end", evaluation)
        self.assertIn("llm_judge", evaluation)
        self.assertTrue(evaluation["collect"]["metrics"]["relevance"]["passed"])
        self.assertTrue(evaluation["generate"]["metrics"]["information_utilization"]["passed"])

    def test_decision_query_passes_rule_based_checks(self) -> None:
        result = self.pipeline.run("给我一个稳健投资组合建议")
        evaluation = result.evaluation

        self.assertEqual(evaluation["status"], "passed")
        self.assertTrue(evaluation["generate"]["metrics"]["correctness"]["passed"])
        self.assertTrue(evaluation["generate"]["metrics"]["logic"]["passed"])
        self.assertTrue(evaluation["end_to_end"]["metrics"]["user_need_satisfaction"]["passed"])
        self.assertEqual(evaluation["llm_judge"]["verdict"], "approve")

    def test_chat_query_is_not_penalized_for_missing_collection(self) -> None:
        result = self.pipeline.run("你是谁？")
        evaluation = result.evaluation

        self.assertEqual(evaluation["status"], "passed")
        self.assertEqual(evaluation["collect"]["average_score"], 1.0)
        self.assertEqual(evaluation["generate"]["metrics"]["information_utilization"]["score"], 1.0)

    def test_evaluator_flags_invalid_investment_plan(self) -> None:
        broken_sample = {
            "output": {
                "type": "investment_plan",
                "answer": "这是一个不完整的方案。",
                "assets": ["沪深300ETF", "国债ETF", "黄金ETF"],
                "weights": {
                    "沪深300ETF": 0.5,
                    "国债ETF": 0.3,
                    "黄金ETF": 0.4,
                },
                "rationale": ["理由一"],
                "risk_warning": "",
            },
            "meta": {
                "tools_used": ["news", "asset"],
            },
        }
        collected_data = {
            "tools_used": ["news", "asset"],
            "news": {"headlines": ["模拟新闻"], "themes": ["稳健配置"]},
            "assets": [
                {"asset": "沪深300ETF"},
                {"asset": "国债ETF"},
                {"asset": "黄金ETF"},
            ],
        }

        result = self.evaluator.evaluate(
            query="给我一个稳健投资组合建议",
            answer="这是一个不完整的方案。",
            intent="decision",
            collected_data=collected_data,
            sample=broken_sample,
        )

        self.assertEqual(result.status, "needs_review")
        self.assertFalse(result.generate.metrics["correctness"].passed)
        self.assertFalse(result.generate.metrics["logic"].passed)
        self.assertEqual(result.llm_judge.verdict, "revise")


if __name__ == "__main__":
    unittest.main()
