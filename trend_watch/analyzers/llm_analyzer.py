"""LLM 分析模块（第二阶段启用）。"""

import json
import logging
import os
from typing import Any

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """你是中国市场趋势分析师和早期创业顾问。

请分析以下话题列表，并判断：
1. 哪些只是短期热点？
2. 哪些可能是持续趋势？
3. 哪些适合做内容？
4. 哪些适合做网站/AI 工具？
5. 哪些适合做付费服务？
6. 哪些不建议碰，因为敏感、短命或商业化弱？
7. 今天最应该验证的 3 个方向是什么？

请输出 JSON 数组，每个对象包含：
- topic
- trend_type
- target_users
- pain_point
- monetization_paths
- risk
- next_action"""


def analyze_with_llm(
    topic_features: list[dict],
    config: dict[str, Any],
) -> list[dict] | None:
    """使用 LLM 对 Top 话题做深度分析。

    Returns:
        分析结果列表，失败时返回 None
    """
    llm_config = config.get("llm", {})
    if not llm_config.get("enabled", False):
        logger.info("LLM 分析未启用")
        return None

    provider = llm_config.get("provider", "openai")
    model = llm_config.get("model", "gpt-4.1-mini")
    api_key_env = llm_config.get("api_key_env", "OPENAI_API_KEY")

    api_key = os.environ.get(api_key_env)
    if not api_key:
        logger.warning("LLM API Key 未设置 (环境变量: %s)", api_key_env)
        return None

    # 仅分析 Top 20
    top_topics = topic_features[:20]

    topics_text = _format_topics_for_llm(top_topics)

    try:
        if provider == "openai":
            result = _call_openai(api_key, model, topics_text)
        else:
            logger.warning("不支持的 LLM provider: %s", provider)
            return None

        return _parse_llm_result(result, top_topics)
    except Exception as e:
        logger.error("LLM 分析出错: %s", e)
        return None


def _format_topics_for_llm(topic_features: list[dict]) -> str:
    """格式化话题列表供 LLM 分析。"""
    lines = []
    for i, feat in enumerate(topic_features, 1):
        lines.append(
            f"{i}. {feat.get('topic', '')} "
            f"[热度={feat.get('avg_heat', 0):.0f}, "
            f"趋势分={feat.get('trend_score', 0)}, "
            f"平台={', '.join(feat.get('platforms', []))}, "
            f"连续={feat.get('active_days', 0)}天, "
            f"商业化={feat.get('business_level', 'N/A')}]"
        )
    return "\n".join(lines)


def _call_openai(api_key: str, model: str, topics_text: str) -> str:
    """调用 OpenAI API。"""
    import requests

    response = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model": model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"请分析以下话题：\n\n{topics_text}"},
            ],
            "temperature": 0.7,
            "max_tokens": 2000,
        },
        timeout=60,
    )
    response.raise_for_status()
    data = response.json()
    return data["choices"][0]["message"]["content"]


def _parse_llm_result(
    llm_text: str, topic_features: list[dict]
) -> list[dict]:
    """解析 LLM 返回的 JSON 结果。"""
    try:
        # 尝试提取 JSON
        if "```json" in llm_text:
            start = llm_text.find("```json") + 7
            end = llm_text.find("```", start)
            llm_text = llm_text[start:end].strip()
        elif "```" in llm_text:
            start = llm_text.find("```") + 3
            end = llm_text.find("```", start)
            llm_text = llm_text[start:end].strip()

        results = json.loads(llm_text)
        if isinstance(results, dict):
            results = [results]
        return results
    except (json.JSONDecodeError, ValueError) as e:
        logger.warning("LLM 结果解析失败: %s", e)
        return [{"raw": llm_text}]
