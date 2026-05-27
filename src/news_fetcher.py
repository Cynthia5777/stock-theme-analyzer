import os
import contextlib
import yfinance as yf
from datetime import datetime

try:
    import akshare as ak
    AKSHARE_AVAILABLE = True
except Exception:
    AKSHARE_AVAILABLE = False

_PROXY_KEYS = ["http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY", "all_proxy", "ALL_PROXY"]

@contextlib.contextmanager
def _no_proxy():
    saved = {k: os.environ.pop(k, None) for k in _PROXY_KEYS}
    try:
        yield
    finally:
        for k, v in saved.items():
            if v is not None:
                os.environ[k] = v


def fetch_cn_news(keyword: str, limit: int = 8) -> list[dict]:
    """从东方财富获取A股相关新闻。"""
    if not AKSHARE_AVAILABLE:
        return []
    results = []
    try:
        with _no_proxy():
            df = ak.stock_news_em(symbol=keyword)
        for _, row in df.head(limit).iterrows():
            results.append({
                "title": row.get("新闻标题", ""),
                "url": row.get("新闻链接", ""),
                "source": row.get("文章来源", "东方财富"),
                "date": str(row.get("发布时间", ""))[:10],
                "lang": "zh",
            })
    except Exception:
        pass
    return results


def fetch_us_news(ticker: str, limit: int = 8) -> list[dict]:
    """从 Yahoo Finance 获取美股/港股新闻。"""
    results = []
    try:
        tf = yf.Ticker(ticker)
        for item in (tf.news or [])[:limit]:
            # yfinance 新版本结构
            content = item.get("content", {})
            title = content.get("title", item.get("title", ""))
            url = (
                content.get("canonicalUrl", {}).get("url", "")
                or item.get("link", "")
            )
            pub = content.get("pubDate", item.get("providerPublishTime", ""))
            if isinstance(pub, int):
                pub = datetime.fromtimestamp(pub).strftime("%Y-%m-%d")
            elif pub:
                pub = str(pub)[:10]
            source = content.get("provider", {}).get("displayName", "Yahoo Finance")
            if title:
                results.append({
                    "title": title,
                    "url": url,
                    "source": source,
                    "date": pub,
                    "lang": "en",
                })
    except Exception:
        pass
    return results


def fetch_news(theme: str, stocks: list[dict], market: str, limit: int = 8) -> list[dict]:
    """根据市场和主题汇总新闻，去重后返回。"""
    news: list[dict] = []

    if market in ("CN", "ALL"):
        news += fetch_cn_news(theme, limit)

    # 用第一个美股/港股标的拉英文新闻
    for s in stocks:
        if s["market"] in ("US", "HK") and len(news) < limit * 2:
            ticker = s["code"] if s["market"] == "US" else f"{s['code']}.HK"
            news += fetch_us_news(ticker, limit // 2)

    # 按日期降序、去重
    seen = set()
    unique = []
    for n in sorted(news, key=lambda x: x.get("date", ""), reverse=True):
        if n["title"] not in seen:
            seen.add(n["title"])
            unique.append(n)
        if len(unique) >= limit:
            break
    return unique
