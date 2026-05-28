import time
import requests
import yfinance as yf
from datetime import datetime

from src.stock_data import cn_to_yf

_DIRECT = {"http": None, "https": None}
_HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}


def fetch_cn_news(keyword: str, cn_stocks: list[str] | None = None, limit: int = 8) -> list[dict]:
    """
    A股新闻抓取策略（依次尝试，直至凑足 limit 条）：
    1. 东方财富关键词搜索（国内直连有效）
    2. Yahoo Finance 个股新闻（VPN 环境回退，.SS/.SZ）
    3. 新浪财经搜索 JSON API
    """
    results: list[dict] = []

    # 1. 东方财富
    try:
        url = "https://np-listapi.eastmoney.com/comm/wap/getListInfo"
        params = {"client": "wap", "type": "1", "keyword": keyword, "pageSize": limit, "pageIndex": 1}
        resp = requests.get(url, params=params, proxies=_DIRECT, headers=_HEADERS, timeout=8)
        for item in resp.json().get("data", {}).get("list", [])[:limit]:
            title = item.get("title", "")
            if title:
                results.append({
                    "title": title,
                    "url": item.get("url", item.get("articleUrl", "")),
                    "source": item.get("mediaName", "东方财富"),
                    "date": str(item.get("updateTime", item.get("showTime", "")))[:10],
                    "lang": "zh",
                })
    except Exception:
        pass

    # 2. Yahoo Finance 个股新闻（VPN 环境回退，加间隔避免限速）
    if len(results) < 3 and cn_stocks:
        for code in cn_stocks[:4]:
            time.sleep(0.5)
            for item in fetch_us_news(cn_to_yf(code), 3):
                results.append(item)
            if len(results) >= limit:
                break

    # 3. 新浪财经搜索
    if len(results) < 3:
        try:
            url3 = "https://search.sina.com.cn/json.php"
            params3 = {"q": keyword, "range": "all", "c": "news", "num": limit, "page": 1}
            resp3 = requests.get(url3, params=params3, headers=_HEADERS, timeout=8)
            for item in resp3.json().get("result", {}).get("list", [])[:limit]:
                title = item.get("intro", item.get("title", ""))
                if title:
                    results.append({
                        "title": title,
                        "url": item.get("url", ""),
                        "source": item.get("media", "新浪财经"),
                        "date": str(item.get("datetime", ""))[:10],
                        "lang": "zh",
                    })
        except Exception:
            pass

    return results[:limit]


def fetch_us_news(ticker: str, limit: int = 8) -> list[dict]:
    results = []
    try:
        tf = yf.Ticker(ticker)
        for item in (tf.news or [])[:limit]:
            content = item.get("content", {})
            title = content.get("title", item.get("title", ""))
            url = content.get("canonicalUrl", {}).get("url", "") or item.get("link", "")
            pub = content.get("pubDate", item.get("providerPublishTime", ""))
            if isinstance(pub, int):
                pub = datetime.fromtimestamp(pub).strftime("%Y-%m-%d")
            elif pub:
                pub = str(pub)[:10]
            source = content.get("provider", {}).get("displayName", "Yahoo Finance")
            if title:
                results.append({"title": title, "url": url, "source": source, "date": pub, "lang": "en"})
    except Exception:
        pass
    return results


def fetch_news(
    theme: str,
    stocks: list[dict],
    market: str,
    limit: int = 8,
    cn_codes: list[str] | None = None,
) -> list[dict]:
    news: list[dict] = []

    if market in ("CN", "ALL"):
        news += fetch_cn_news(theme, cn_codes or [], limit)

    for s in stocks:
        if s["market"] in ("US", "HK") and len(news) < limit * 2:
            ticker = s["code"] if s["market"] == "US" else f"{s['code']}.HK"
            news += fetch_us_news(ticker, limit // 2)

    seen: set[str] = set()
    unique: list[dict] = []
    for n in sorted(news, key=lambda x: x.get("date", ""), reverse=True):
        if n["title"] not in seen:
            seen.add(n["title"])
            unique.append(n)
        if len(unique) >= limit:
            break
    return unique
