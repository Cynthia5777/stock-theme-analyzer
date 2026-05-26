from src import llm_client, stock_data, news_fetcher
from src.config import NEWS_LIMIT


def run_analysis(theme: str, market: str) -> dict:
    """
    完整分析流程：
    1. LLM识别相关股票
    2. 并行拉取股价数据
    3. 拉取新闻
    4. LLM生成报告
    返回结构化结果供前端渲染。
    """
    # Step 1: 识别股票
    stocks = llm_client.identify_stocks(theme, market)

    # Step 2: 补充股价数据
    enriched_stocks = []
    for s in stocks:
        data = stock_data.fetch_stock(s["code"], s["market"])
        enriched = {**s, **{k: v for k, v in data.items() if k != "df"}}
        enriched["df"] = data.get("df")
        enriched_stocks.append(enriched)

    # Step 3: 拉取新闻
    news = news_fetcher.fetch_news(theme, stocks, market, NEWS_LIMIT)

    # Step 4: LLM分析
    analysis = llm_client.generate_analysis(theme, market, enriched_stocks, news)

    # 把新闻摘要和原始新闻合并（对齐index）
    summaries = {item["index"]: item["key_point"] for item in analysis.get("news_summaries", [])}
    for i, n in enumerate(news):
        n["key_point"] = summaries.get(i + 1, "")

    return {
        "theme": theme,
        "market": market,
        "stocks": enriched_stocks,
        "news": news,
        "analysis": analysis,
    }
