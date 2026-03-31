import unittest

from pipeline import SynthFlowPipeline


class TestSynthFlowStage4GenerateLayer(unittest.TestCase):
    def setUp(self) -> None:
        self.pipeline = SynthFlowPipeline()

    def test_info_query_produces_structured_sample(self) -> None:
        result = self.pipeline.run("A股今天走势如何？")

        self.assertEqual(result.sample["instruction"], "A股今天走势如何？")
        self.assertIn("context", result.sample["input"])
        self.assertIn("collected_data", result.sample["input"])
        self.assertEqual(result.sample["output"]["type"], "info_answer")
        self.assertIn("summary_points", result.sample["output"])
        self.assertIn("risk_warning", result.sample["output"])
        self.assertEqual(result.sample["meta"]["intent"], "info")

    def test_decision_query_contains_assets_weights_rationale_and_risk(self) -> None:
        result = self.pipeline.run("给我一个稳健投资组合建议")
        output = result.sample["output"]

        self.assertEqual(output["type"], "investment_plan")
        self.assertEqual(len(output["assets"]), 3)
        self.assertAlmostEqual(sum(output["weights"].values()), 1.0)
        self.assertEqual(len(output["rationale"]), 3)
        self.assertIn("投资建议", output["risk_warning"])

    def test_generator_metadata_tracks_tools_used(self) -> None:
        result = self.pipeline.run("A股今天走势如何？")
        self.assertEqual(result.sample["meta"]["tools_used"], ["news", "asset"])
        self.assertEqual(
            result.sample["input"]["collected_data"]["tools_used"],
            ["news", "asset"],
        )

    def test_pipeline_keeps_answer_text_for_cli(self) -> None:
        result = self.pipeline.run("给我一个稳健投资组合建议")
        self.assertIn("风险提示", result.answer)
        self.assertEqual(result.answer, result.sample["output"]["answer"])


if __name__ == "__main__":
    unittest.main()
