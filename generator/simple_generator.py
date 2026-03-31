from typing import Any, Mapping

from context_manager import ConversationContext
from generator.base import Generator
from generator.schema import SFTSample
from intent_classifier import Intent
from planner import ExecutionPlan


class SimpleGenerator(Generator):
    """Generate deterministic structured SFT samples for the modular architecture."""

    def generate(
        self,
        query: str,
        intent: Intent,
        plan: ExecutionPlan,
        collected_data: Mapping[str, Any],
        context: ConversationContext,
    ) -> SFTSample:
        handlers = {
            "chat": self._generate_chat_response,
            "info": self._generate_info_response,
            "decision": self._generate_decision_response,
        }
        output = handlers[intent](query, plan, collected_data, context)
        return self._build_sample(
            query=query,
            intent=intent,
            plan=plan,
            collected_data=collected_data,
            context=context,
            output=output,
        )

    def _build_sample(
        self,
        query: str,
        intent: Intent,
        plan: ExecutionPlan,
        collected_data: Mapping[str, Any],
        context: ConversationContext,
        output: Mapping[str, Any],
    ) -> SFTSample:
        return SFTSample(
            instruction=query,
            input={
                "context": {
                    "active_query": context.active_query,
                    "history_size": len(context.turns),
                    "history": [
                        {
                            "query": turn.query,
                            "answer": turn.answer,
                            "intent": turn.intent,
                        }
                        for turn in context.turns
                    ],
                    "last_intent": context.turns[-1].intent if context.turns else None,
                    "context_strategy": context.last_strategy,
                    "context_reason": context.last_reason,
                },
                "collected_data": dict(collected_data),
            },
            output=dict(output),
            meta={
                "intent": intent,
                "complexity": plan.complexity,
                "generation_type": output["type"],
                "tools_used": list(collected_data.get("tools_used", [])),
            },
        )

    def _generate_chat_response(
        self,
        query: str,
        plan: ExecutionPlan,
        collected_data: Mapping[str, Any],
        context: ConversationContext,
    ) -> Mapping[str, Any]:
        history_note = (
            f" 当前会话已保留 {len(context.turns)} 轮历史上下文。"
            if context.turns
            else ""
        )
        answer = (
            "我是 SynthFlow 的 Stage 7 原型系统，当前已经可以生成结构化 SFT 样本、执行自动评估，并支持多轮上下文。"
            " 这个版本仍然不会调用真实外部数据，"
            "但已经具备意图分类、规划、mock 收集、结构化生成与评估接口。"
            f"{history_note}"
        )
        return {
            "type": "chat_answer",
            "answer": answer,
            "limitations": [
                "当前闲聊样本仅用于占位，重点能力仍是信息问答和投资方案生成。",
                "所有内容均为 mock 数据，不代表真实金融建议。",
            ],
        }

    def _generate_info_response(
        self,
        query: str,
        plan: ExecutionPlan,
        collected_data: Mapping[str, Any],
        context: ConversationContext,
    ) -> Mapping[str, Any]:
        tools_used = collected_data.get("tools_used", [])
        news = collected_data.get("news", {})
        headlines = news.get("headlines", [])
        headline = headlines[0] if headlines else "暂无模拟新闻线索。"
        history_note = (
            f" 已结合前 {len(context.turns)} 轮对话上下文。"
            if context.turns
            else ""
        )
        summary_points = [
            "当前市场情绪偏谨慎，权益资产可能呈现震荡分化。",
            headline,
            f"收集层已执行 {len(tools_used)} 次 mock 工具调用。",
        ]
        answer = (
            f"针对问题“{query}”，以下是模拟市场摘要：当前市场情绪偏谨慎，"
            "权益资产可能呈现震荡分化，防御性板块相对更稳。"
            f" 关键线索：{headline}"
            f" 当前计划步骤数为 {len(plan.steps)}，收集层已执行 {len(tools_used)} 次 mock 工具调用。"
            f"{history_note}"
            " 请注意，这是一段 mock 信息摘要，仅用于演示 SynthFlow 的 Stage 7 流程，"
            "不代表真实行情、新闻或研究结论。"
        )

        return {
            "type": "info_answer",
            "answer": answer,
            "summary_points": summary_points,
            "risk_warning": "本样本使用 mock 收集结果生成，仅用于 Stage 7 演示，不代表真实市场信息。",
        }

    def _generate_decision_response(
        self,
        query: str,
        plan: ExecutionPlan,
        collected_data: Mapping[str, Any],
        context: ConversationContext,
    ) -> Mapping[str, Any]:
        assets = collected_data.get("assets", [])
        asset_names = [asset["asset"] for asset in assets]
        selected_assets = self._select_portfolio_assets(asset_names)
        profile_name, profile_explanation = self._resolve_risk_profile(query, context)
        weights = self._build_weights(selected_assets, profile_name)
        history_note = (
            f" 已结合前 {len(context.turns)} 轮对话上下文对组合进行调整。"
            if context.turns
            else ""
        )
        rationale = [
            f"{selected_assets[0]} 配置为 {int(weights[selected_assets[0]] * 100)}%，{self._asset_rationale(selected_assets[0], profile_name, 0)}",
            f"{selected_assets[1]} 配置为 {int(weights[selected_assets[1]] * 100)}%，{self._asset_rationale(selected_assets[1], profile_name, 1)}",
            f"{selected_assets[2]} 配置为 {int(weights[selected_assets[2]] * 100)}%，{self._asset_rationale(selected_assets[2], profile_name, 2)}",
        ]
        risk_warning = (
            "以上内容仅为演示用途的模拟建议，不构成真实投资建议，"
            "实际决策前需结合你的风险承受能力、期限和真实市场数据。"
        )
        answer = (
            f"基于“{query}”的 {profile_name}型 mock 配置建议："
            f" {selected_assets[0]} {int(weights[selected_assets[0]] * 100)}%，{self._asset_answer_phrase(selected_assets[0], profile_name, 0)}；"
            f" {selected_assets[1]} {int(weights[selected_assets[1]] * 100)}%，{self._asset_answer_phrase(selected_assets[1], profile_name, 1)}；"
            f" {selected_assets[2]} {int(weights[selected_assets[2]] * 100)}%，{self._asset_answer_phrase(selected_assets[2], profile_name, 2)}。"
            f" 配置理由是结合收集层返回的模拟新闻与标的线索，{profile_explanation}。"
            f"{history_note}"
            f" 风险提示：{risk_warning}"
        )

        return {
            "type": "investment_plan",
            "answer": answer,
            "assets": selected_assets,
            "weights": weights,
            "rationale": rationale,
            "risk_warning": risk_warning,
            "risk_profile": profile_name,
        }

    def _select_portfolio_assets(self, asset_names: list[str]) -> list[str]:
        defaults = ["沪深300ETF", "国债ETF", "黄金ETF"]
        selected_assets = list(asset_names[:3])
        for default_asset in defaults:
            if len(selected_assets) >= 3:
                break
            if default_asset not in selected_assets:
                selected_assets.append(default_asset)
        return selected_assets[:3]

    def _resolve_risk_profile(
        self,
        query: str,
        context: ConversationContext,
    ) -> tuple[str, str]:
        lowered_query = query.lower()

        if any(keyword in lowered_query for keyword in ("保守", "稳一点", "稳健一点", "降低风险", "防守")):
            return "保守", "主动下调权益暴露，并提升债券与黄金的防御比重"

        if any(keyword in lowered_query for keyword in ("激进", "进取", "提高收益", "更大胆", "冒险")):
            return "进取", "主动提高权益仓位，并降低防御资产的占比"

        if context.turns and context.turns[-1].intent == "decision":
            return "稳健", "延续上一轮的组合思路，维持增长、稳健和分散的平衡"

        return "稳健", "兼顾增长、稳健和风险分散"

    def _build_weights(self, assets: list[str], profile_name: str) -> Mapping[str, float]:
        if profile_name == "保守":
            weight_values = (0.3, 0.45, 0.25)
        elif profile_name == "进取":
            weight_values = (0.65, 0.2, 0.15)
        else:
            weight_values = (0.5, 0.3, 0.2)

        return {
            assets[0]: weight_values[0],
            assets[1]: weight_values[1],
            assets[2]: weight_values[2],
        }

    def _asset_rationale(self, asset: str, profile_name: str, index: int) -> str:
        if profile_name == "保守":
            if index == 0:
                return "保留基础增长敞口，但仓位低于基准配置。"
            if index == 1:
                return "作为组合核心稳定器，承担更高比例的防守任务。"
            return "补充避险与分散化，对冲权益波动。"

        if profile_name == "进取":
            if index == 0:
                return "作为主要收益来源，承担更高比例的增长暴露。"
            if index == 1:
                return "保留必要的稳定仓位，但比重低于基准配置。"
            return "维持一定对冲能力，避免组合过于单一。"

        if index == 0:
            return "作为核心权益仓位，承担增长暴露。"
        if index == 1:
            return "用于增强组合稳定性，缓冲波动。"
        return "提供避险和分散化补充。"

    def _asset_answer_phrase(self, asset: str, profile_name: str, index: int) -> str:
        if profile_name == "保守":
            if index == 0:
                return "保留基础权益敞口，但明显低于上一版的进攻性仓位"
            if index == 1:
                return "作为更高权重的稳定底仓，用于降低组合波动"
            return "补充避险属性，提升组合在不确定环境下的防守能力"

        if profile_name == "进取":
            if index == 0:
                return "提高权益仓位，以增强潜在收益弹性"
            if index == 1:
                return "保留必要稳定器，但不再作为组合重心"
            return "提供一定对冲能力，避免完全暴露于单一风险"

        if index == 0:
            return "用于获取宽基权益敞口"
        if index == 1:
            return "用于提升组合稳定性"
        return "用于补充避险属性"
