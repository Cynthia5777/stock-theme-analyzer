import time
from src import llm_client, stock_data, news_fetcher
from src.config import NEWS_LIMIT


def run_analysis(theme: str, market: str) -> dict:
    # Step 1: 识别股票
    stocks = llm_client.identify_stocks(theme, market)

    # Step 2: 补充股价数据（yfinance 有限速，每次请求间隔 0.4s）
    enriched_stocks = []
    for i, s in enumerate(stocks):
        if i > 0:
            time.sleep(0.4)
        data = stock_data.fetch_stock(s["code"], s["market"])
        enriched = {**s, **{k: v for k, v in data.items() if k != "df"}}
        enriched["df"] = data.get("df")
        enriched_stocks.append(enriched)

    # Step 3: 拉取新闻（A股传入代码列表以支持 VPN 环境回退）
    cn_codes = [s["code"] for s in stocks if s["market"] == "CN"]
    news = news_fetcher.fetch_news(theme, stocks, market, NEWS_LIMIT, cn_codes=cn_codes)

    # Step 4: LLM分析
    analysis = llm_client.generate_analysis(theme, market, enriched_stocks, news)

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
