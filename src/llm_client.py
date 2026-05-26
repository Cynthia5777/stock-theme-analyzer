import json
from openai import OpenAI
from src.config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL


def _get_client() -> OpenAI:
    return OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)


def identify_stocks(theme: str, market: str) -> list[dict]:
    """根据主题和市场，返回相关股票列表。"""
    market_hint = {
        "CN": "只返回A股（沪深两市）股票，使用6位数字代码",
        "HK": "只返回港股股票，使用.HK后缀格式",
        "US": "只返回美股股票，使用英文Ticker",
        "ALL": "可包含A股、港股、美股，覆盖最相关的标的",
    }.get(market, "")

    prompt = f"""你是一位专业的股票分析师。用户输入了一个投资主题，请识别与该主题最相关的5-8只股票。

主题：{theme}
市场要求：{market_hint}

请以JSON数组返回，格式如下（不要有其他文字）：
[
  {{"name": "宁德时代", "code": "300750", "market": "CN", "reason": "动力电池龙头"}},
  {{"name": "Tesla", "code": "TSLA", "market": "US", "reason": "全球电动车龙头"}}
]

字段说明：
- code: A股用6位数字，港股用数字.HK，美股用英文Ticker
- market: CN/HK/US
- reason: 一句话说明与主题的关联"""

    client = _get_client()
    resp = client.chat.completions.create(
        model=DEEPSEEK_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
    )
    raw = resp.choices[0].message.content.strip()
    # 去掉可能的markdown代码块
    raw = raw.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    return json.loads(raw)


def generate_analysis(
    theme: str,
    market: str,
    stocks: list[dict],
    news_items: list[dict],
) -> dict:
    """综合股票数据和新闻，生成主题分析报告。"""
    stocks_text = "\n".join(
        f"- {s['name']}({s['code']}): "
        f"现价{s.get('current_price', 'N/A')} "
        f"近期涨跌{s.get('pct_change', 'N/A')}%"
        for s in stocks
    )
    news_text = "\n".join(
        f"[{i+1}] {n['title']} ({n['source']}, {n['date']})"
        for i, n in enumerate(news_items[:NEWS_LIMIT])
    )

    prompt = f"""你是一位服务于量化公司的资深主观分析师，请对以下投资主题进行深度分析。

## 用户关注主题
{theme}（市场范围：{market}）

## 相关标的近期表现
{stocks_text}

## 近期相关新闻
{news_text}

请输出以下JSON格式的分析报告（不要有其他文字）：
{{
  "summary": "主题一句话总结（20字以内）",
  "logic": "主题投资逻辑（核心驱动力，150字以内）",
  "impact": "对相关标的的影响分析（利多/利空/中性，分别说明，150字以内）",
  "risks": "主要风险因素（100字以内）",
  "outlook": "短期展望（乐观/中性/谨慎，并说明理由，80字以内）",
  "news_summaries": [
    {{"index": 1, "key_point": "这条新闻的核心信息（30字以内）"}}
  ]
}}"""

    from src.config import NEWS_LIMIT  # 避免循环导入

    client = _get_client()
    resp = client.chat.completions.create(
        model=DEEPSEEK_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.5,
    )
    raw = resp.choices[0].message.content.strip()
    raw = raw.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    return json.loads(raw)
