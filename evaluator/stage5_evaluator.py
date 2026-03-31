import logging
from typing import Any, Dict, List, Mapping

from evaluator.base import (
    EvaluationResult,
    Evaluator,
    MetricResult,
    MockLLMJudgeResult,
    SectionEvaluation,
)
from intent_classifier import Intent


logger = logging.getLogger(__name__)
logger.addHandler(logging.NullHandler())


class Stage5Evaluator(Evaluator):
    """Run rule-based evaluation plus a deterministic mock LLM judge."""

    def evaluate(
        self,
        query: str,
        answer: str,
        intent: Intent,
        collected_data: Mapping[str, Any],
        sample: Mapping[str, Any],
    ) -> EvaluationResult:
        collect_section = self._evaluate_collect(intent, collected_data)
        generate_section = self._evaluate_generate(intent, answer, collected_data, sample)
        end_to_end_section = self._evaluate_end_to_end(intent, answer, sample)
        llm_judge = self._evaluate_mock_llm_judge(
            intent=intent,
            collect_section=collect_section,
            generate_section=generate_section,
            end_to_end_section=end_to_end_section,
        )

        status = (
            "passed"
            if collect_section.passed
            and generate_section.passed
            and end_to_end_section.passed
            and llm_judge.verdict == "approve"
            else "needs_review"
        )
        summary = self._build_summary(
            intent=intent,
            collect_section=collect_section,
            generate_section=generate_section,
            end_to_end_section=end_to_end_section,
            llm_judge=llm_judge,
        )

        result = EvaluationResult(
            status=status,
            summary=summary,
            collect=collect_section,
            generate=generate_section,
            end_to_end=end_to_end_section,
            llm_judge=llm_judge,
        )
        logger.info(
            "Evaluation completed intent=%s status=%s llm_verdict=%s",
            intent,
            result.status,
            result.llm_judge.verdict,
        )
        return result

    def _evaluate_collect(
        self,
        intent: Intent,
        collected_data: Mapping[str, Any],
    ) -> SectionEvaluation:
        tools_used = list(collected_data.get("tools_used", []))
        news = collected_data.get("news", {})
        assets = list(collected_data.get("assets", []))
        has_news = bool(news.get("headlines"))
        has_assets = bool(assets)
        news_themes = list(news.get("themes", []))

        if intent == "chat":
            metrics = {
                "relevance": self._metric(
                    1.0,
                    "Chat intent does not require external collection, so relevance is satisfied by design.",
                ),
                "coverage": self._metric(
                    1.0,
                    "Chat intent does not require external data coverage.",
                ),
            }
            return self._section("collect", metrics)

        if intent == "info":
            relevance_score = 1.0 if has_news and "news" in tools_used else 0.5 if has_news else 0.0
            coverage_score = (
                1.0
                if has_news and has_assets and len(tools_used) >= 2
                else 0.5
                if has_news
                else 0.0
            )
            metrics = {
                "relevance": self._metric(
                    relevance_score,
                    "Info query should include news context aligned to the question.",
                ),
                "coverage": self._metric(
                    coverage_score,
                    "Info query benefits from both market context and at least one asset-oriented support signal.",
                ),
            }
            return self._section("collect", metrics)

        relevance_score = (
            1.0
            if has_news and has_assets and "asset" in tools_used
            else 0.5
            if has_assets
            else 0.0
        )
        coverage_score = (
            1.0
            if has_news and len(news_themes) >= 1 and len(assets) >= 3
            else 0.5
            if len(assets) >= 2
            else 0.0
        )
        metrics = {
            "relevance": self._metric(
                relevance_score,
                "Decision query should collect both market context and investable asset candidates.",
            ),
            "coverage": self._metric(
                coverage_score,
                "Decision query should cover enough context to support a diversified allocation.",
            ),
        }
        return self._section("collect", metrics)

    def _evaluate_generate(
        self,
        intent: Intent,
        answer: str,
        collected_data: Mapping[str, Any],
        sample: Mapping[str, Any],
    ) -> SectionEvaluation:
        output = sample.get("output", {})
        meta = sample.get("meta", {})
        tools_used = list(collected_data.get("tools_used", []))
        collected_assets = [asset.get("asset") for asset in collected_data.get("assets", [])]

        if intent == "chat":
            metrics = {
                "correctness": self._metric(
                    1.0 if output.get("type") == "chat_answer" and bool(answer) else 0.0,
                    "Chat response should return a non-empty chat_answer sample.",
                ),
                "logic": self._metric(
                    1.0 if bool(output.get("limitations")) else 0.5,
                    "Chat response should state its capability boundary clearly.",
                ),
                "information_utilization": self._metric(
                    1.0 if not meta.get("tools_used") else 0.0,
                    "Chat intent should not pretend to use collected tool outputs.",
                ),
            }
            return self._section("generate", metrics)

        if intent == "info":
            summary_points = list(output.get("summary_points", []))
            news = collected_data.get("news", {})
            headlines = list(news.get("headlines", []))
            headline = headlines[0] if headlines else ""
            used_headline = headline in answer or headline in " ".join(summary_points)
            tools_match = list(meta.get("tools_used", [])) == tools_used

            metrics = {
                "correctness": self._metric(
                    1.0
                    if output.get("type") == "info_answer"
                    and bool(answer)
                    and bool(output.get("risk_warning"))
                    and len(summary_points) >= 2
                    else 0.0,
                    "Info answer should include structured summary points and a risk warning.",
                ),
                "logic": self._metric(
                    1.0 if "关键线索" in answer and len(summary_points) >= 3 else 0.5 if len(summary_points) >= 2 else 0.0,
                    "Info answer should present a coherent summary backed by explicit highlights.",
                ),
                "information_utilization": self._metric(
                    1.0 if used_headline and tools_match else 0.5 if used_headline or tools_match else 0.0,
                    "Info answer should visibly use collected news signals and preserve tool metadata.",
                ),
            }
            return self._section("generate", metrics)

        output_assets = list(output.get("assets", []))
        weights = output.get("weights", {})
        rationale = list(output.get("rationale", []))
        risk_warning = output.get("risk_warning", "")
        total_weight = sum(weights.values()) if isinstance(weights, dict) else 0.0
        asset_alignment = bool(output_assets) and set(output_assets).issubset(set(collected_assets))
        weight_keys_match = isinstance(weights, dict) and set(output_assets) == set(weights.keys())

        metrics = {
            "correctness": self._metric(
                1.0
                if output.get("type") == "investment_plan"
                and len(output_assets) == 3
                and abs(total_weight - 1.0) < 1e-9
                and bool(risk_warning)
                else 0.0,
                "Investment plan should include three assets, normalized weights, and a risk warning.",
            ),
            "logic": self._metric(
                1.0
                if len(rationale) == len(output_assets) == len(weights) and weight_keys_match
                else 0.5
                if bool(rationale)
                else 0.0,
                "Investment plan should keep assets, weights, and rationale aligned.",
            ),
            "information_utilization": self._metric(
                1.0 if asset_alignment and list(meta.get("tools_used", [])) == tools_used else 0.5 if asset_alignment else 0.0,
                "Investment plan should use assets returned by the collect layer and preserve tool lineage.",
            ),
        }
        return self._section("generate", metrics)

    def _evaluate_end_to_end(
        self,
        intent: Intent,
        answer: str,
        sample: Mapping[str, Any],
    ) -> SectionEvaluation:
        output = sample.get("output", {})

        if intent == "chat":
            score = 1.0 if output.get("type") == "chat_answer" and bool(answer) else 0.0
            metrics = {
                "user_need_satisfaction": self._metric(
                    score,
                    "Chat query should receive a direct conversational response.",
                )
            }
            return self._section("end_to_end", metrics)

        if intent == "info":
            score = (
                1.0
                if output.get("type") == "info_answer" and "模拟市场摘要" in answer and "投资组合" not in answer
                else 0.0
            )
            metrics = {
                "user_need_satisfaction": self._metric(
                    score,
                    "Info query should return a market-oriented summary rather than a portfolio recommendation.",
                )
            }
            return self._section("end_to_end", metrics)

        score = (
            1.0
            if output.get("type") == "investment_plan" and "风险提示" in answer and len(output.get("assets", [])) >= 3
            else 0.0
        )
        metrics = {
            "user_need_satisfaction": self._metric(
                score,
                "Decision query should return a portfolio-style answer with explicit risk disclosure.",
            )
        }
        return self._section("end_to_end", metrics)

    def _evaluate_mock_llm_judge(
        self,
        intent: Intent,
        collect_section: SectionEvaluation,
        generate_section: SectionEvaluation,
        end_to_end_section: SectionEvaluation,
    ) -> MockLLMJudgeResult:
        section_scores = {
            "collect": collect_section.average_score,
            "generate": generate_section.average_score,
            "end_to_end": end_to_end_section.average_score,
        }
        overall_score = round(sum(section_scores.values()) / len(section_scores), 3)
        weakest_section = min(section_scores, key=section_scores.get)
        verdict = "approve" if overall_score >= 0.75 else "revise"
        rationale = (
            f"Mock judge for intent={intent} gives overall score {overall_score:.2f}; "
            f"weakest section is {weakest_section}."
        )
        return MockLLMJudgeResult(
            score=overall_score,
            verdict=verdict,
            rationale=rationale,
        )

    def _section(
        self,
        name: str,
        metrics: Dict[str, MetricResult],
    ) -> SectionEvaluation:
        average_score = round(
            sum(metric.score for metric in metrics.values()) / len(metrics),
            3,
        )
        passed = all(metric.passed for metric in metrics.values())
        return SectionEvaluation(
            name=name,
            metrics=metrics,
            average_score=average_score,
            passed=passed,
        )

    def _metric(self, score: float, rationale: str) -> MetricResult:
        rounded_score = round(score, 3)
        return MetricResult(
            score=rounded_score,
            passed=rounded_score >= 0.6,
            rationale=rationale,
        )

    def _build_summary(
        self,
        intent: Intent,
        collect_section: SectionEvaluation,
        generate_section: SectionEvaluation,
        end_to_end_section: SectionEvaluation,
        llm_judge: MockLLMJudgeResult,
    ) -> str:
        return (
            f"Evaluation summary for intent={intent}: "
            f"collect={collect_section.average_score:.2f}, "
            f"generate={generate_section.average_score:.2f}, "
            f"end_to_end={end_to_end_section.average_score:.2f}, "
            f"mock_llm_verdict={llm_judge.verdict}."
        )
