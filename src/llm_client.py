import json
from openai import OpenAI
from src.config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL, DEEPSEEK_ANALYSIS_MODEL, NEWS_LIMIT


def _get_client() -> OpenAI:
    return OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)


def identify_stocks(theme: str, market: str) -> list[dict]:
    market_hint = {
        "CN": "只返回A股（沪深两市）股票，使用6位数字代码",
        "HK": "只返回港股股票，使用数字.HK格式",
        "US": "只返回美股股票，使用英文Ticker",
        "ALL": "可包含A股、港股、美股，按产业链覆盖最相关的标的",
    }.get(market, "")

    prompt = f"""你是一位顶级买方机构的行业研究员。请识别与以下主题最相关的5-8只股票，优先选择产业链核心受益标的。

主题：{theme}
市场要求：{market_hint}

选股原则：
1. 优先选择行业龙头和核心受益方
2. 兼顾上中下游产业链结构，不只选单一环节
3. 附上每家公司在产业链中的具体位置

请以JSON数组返回（不要有其他文字）：
[
  {{"name": "公司名", "code": "股票代码", "market": "CN/HK/US", "chain_position": "上游/中游/下游", "reason": "核心受益逻辑（20字以内）"}}
]

字段说明：
- code: A股6位数字，港股数字.HK，美股英文Ticker
- chain_position: 该公司在产业链中的位置"""

    client = _get_client()
    resp = client.chat.completions.create(
        model=DEEPSEEK_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
    )
    raw = resp.choices[0].message.content.strip()
    raw = raw.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    return json.loads(raw)


def generate_analysis(
    theme: str,
    market: str,
    stocks: list[dict],
    news_items: list[dict],
) -> dict:
    stocks_text = "\n".join(
        f"- {s['name']}({s['code']}) [{s.get('chain_position','中游')}]: "
        f"现价 {s.get('current_price', 'N/A')}  "
        f"近期涨跌 {s.get('pct_change', 'N/A')}%  "
        f"受益逻辑：{s.get('reason', '')}"
        for s in stocks
    )
    news_text = "\n".join(
        f"[{i+1}] {n['title']} | 来源：{n['source']} | 日期：{n['date']}"
        for i, n in enumerate(news_items[:NEWS_LIMIT])
    )

    prompt = f"""你是一位顶级买方机构的主观选股研究员，服务对象是量化公司的主观策略组。
你的分析必须有观点、有判断、有与市场共识的差异，不是卖方式的信息汇总。

## 研究主题
{theme}（市场：{market}）

## 相关标的近期行情
{stocks_text}

## 近期新闻（按时间排序，请甄别真实性和时效性）
{news_text}

---

请输出以下JSON格式的买方研究报告（不要有其他文字）：

{{
  "summary": "一句话核心结论，必须包含买方判断而非事实陈述（25字以内）",

  "investment_logic": "核心投资逻辑：驱动这个主题的底层变量是什么？为什么现在是好的买入时机？（150字以内）",

  "consensus_diff": "与市场共识的差异点：市场定价反映了什么预期？你认为市场低估或高估了什么？（100字以内）",

  "chain_analysis": "产业链利润分配分析：哪个环节拿走最大价值？哪个环节最容易被压缩？（100字以内）",

  "catalysts": ["催化剂1（具体事件/数据，20字以内）", "催化剂2", "催化剂3"],

  "risks": ["风险1（可证伪的具体风险，20字以内）", "风险2", "风险3"],

  "stock_views": [
    {{
      "name": "公司名",
      "code": "股票代码",
      "stance": "强烈推荐/推荐/中性/回避",
      "moat": "护城河描述（30字以内）",
      "concern": "最大不确定性（20字以内）"
    }}
  ],

  "stock_comparison": [
    {{
      "code": "股票代码",
      "name": "公司名",
      "valuation_view": "高估/合理/低估",
      "upside_pct": 预期涨幅数字（整数，可为负）,
      "risk_reward": "高/中/低",
      "suggested_weight": 建议仓位占比数字（所有标的之和为100，整数）,
      "vs_peers": "相对同业的核心差异（25字以内）"
    }}
  ],

  "position_analysis": {{
    "stance": "积极做多/温和做多/中性/谨慎",
    "top_pick": "首选标的代码",
    "diversification": "集中/均衡/分散",
    "entry_timing": "当前建仓时机评估（40字以内）",
    "portfolio_risk": "主要组合层面风险（30字以内）"
  }},

  "outlook": "乐观/中性/谨慎",
  "outlook_reason": "展望理由，必须指出最关键的观察变量（60字以内）",

  "falsification": "证伪条件：如果发生什么，逻辑需要重新审视？（60字以内）",

  "news_summaries": [
    {{"index": 1, "key_point": "新闻核心信息及对主题的投资含义（35字以内）", "reliability": "高/中/低"}}
  ]
}}"""

    client = _get_client()
    resp = client.chat.completions.create(
        model=DEEPSEEK_ANALYSIS_MODEL,
        messages=[{"role": "user", "content": prompt}],
    )
    raw = resp.choices[0].message.content.strip()
    raw = raw.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    return json.loads(raw)
