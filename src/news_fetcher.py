import requests
import yfinance as yf
from datetime import datetime

_DIRECT = {"http": None, "https": None}
_HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}


def fetch_cn_news(keyword: str, limit: int = 8) -> list[dict]:
    """直接调东方财富新闻 API，proxies=None 绕过本地代理。"""
    results = []
    try:
        url = "https://np-listapi.eastmoney.com/comm/wap/getListInfo"
        params = {
            "client": "wap",
            "type": "1",
            "keyword": keyword,
            "pageSize": limit,
            "pageIndex": 1,
        }
        resp = requests.get(url, params=params, proxies=_DIRECT, headers=_HEADERS, timeout=10)
        items = resp.json().get("data", {}).get("list", [])
        for item in items[:limit]:
            results.append({
                "title": item.get("title", ""),
                "url": item.get("url", item.get("articleUrl", "")),
                "source": item.get("mediaName", "东方财富"),
                "date": str(item.get("updateTime", item.get("showTime", "")))[:10],
                "lang": "zh",
            })
    except Exception:
        pass

    # 备用：东财个股新闻接口
    if not results:
        try:
            url2 = "https://np-anotice-stock.eastmoney.com/api/security/ann"
            params2 = {
                "sr": "-1", "page_size": limit, "page_index": 1,
                "ann_type": "ALL", "client_source": "web", "f_node": "0", "s_node": "0",
            }
            resp2 = requests.get(url2, params=params2, proxies=_DIRECT, headers=_HEADERS, timeout=10)
            items2 = resp2.json().get("data", {}).get("list", [])
            for item in items2[:limit]:
                results.append({
                    "title": item.get("ann_title", ""),
                    "url": "",
                    "source": "东方财富公告",
                    "date": str(item.get("notice_date", ""))[:10],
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
    news: list[dict] = []

    if market in ("CN", "ALL"):
        news += fetch_cn_news(theme, limit)

    for s in stocks:
        if s["market"] in ("US", "HK") and len(news) < limit * 2:
            ticker = s["code"] if s["market"] == "US" else f"{s['code']}.HK"
            news += fetch_us_news(ticker, limit // 2)

    seen = set()
    unique = []
    for n in sorted(news, key=lambda x: x.get("date", ""), reverse=True):
        if n["title"] not in seen:
            seen.add(n["title"])
            unique.append(n)
        if len(unique) >= limit:
            break
    return unique
