import unittest

from collector import AssetTool, MockCollector, NewsTool
from context_manager import ContextManager
from intent_classifier import IntentClassifier
from planner import Planner
from pipeline import SynthFlowPipeline


class TestSynthFlowStage3CollectLayer(unittest.TestCase):
    def test_news_tool_returns_mock_news(self) -> None:
        result = NewsTool().call("提取与问题相关的模拟新闻线索：A股今天走势如何？", {})
        self.assertIn("news", result)
        self.assertIn("headlines", result["news"])
        self.assertGreaterEqual(len(result["news"]["headlines"]), 1)
        self.assertEqual(result["news"]["source"], "mock_news_tool")

    def test_asset_tool_uses_accumulated_context(self) -> None:
        result = AssetTool().call(
            "基于当前问题和已有上下文给出模拟标的线索：给我一个稳健投资组合建议",
            {
                "news": {
                    "sentiment": "balanced",
                    "themes": ["稳健配置", "风险分散", "避险需求"],
                }
            },
        )
        self.assertIn("assets", result)
        self.assertEqual(len(result["assets"]), 3)
        self.assertEqual(result["asset_view"]["sentiment_used"], "balanced")

    def test_collector_executes_multistep_plan(self) -> None:
        classifier = IntentClassifier()
        planner = Planner()
        context_manager = ContextManager()
        collector = MockCollector()
        query = "给我一个稳健投资组合建议"
        context = context_manager.initialize(query)
        plan = planner.create_plan(
            query=query,
            classification=classifier.classify(query),
            context=context_manager.snapshot(context),
        )

        result = collector.collect(query=query, plan=plan, context=context)

        self.assertEqual(result["tools_used"], ["news", "asset"])
        self.assertIn("news", result)
        self.assertEqual(len(result["assets"]), 3)
        self.assertIn("asset_view", result["accumulated_context"])
        self.assertEqual(len(result["tool_trace"]), 2)

    def test_pipeline_uses_collected_tool_outputs(self) -> None:
        pipeline = SynthFlowPipeline()
        result = pipeline.run("A股今天走势如何？")

        self.assertEqual(result.intent, "info")
        self.assertIn("mock 工具调用", result.answer)
        self.assertEqual(pipeline.last_collected_data["tools_used"], ["news", "asset"])


if __name__ == "__main__":
    unittest.main()
