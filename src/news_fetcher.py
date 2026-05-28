from __future__ import annotations

import time
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from urllib.parse import quote

import requests
import yfinance as yf
from datetime import datetime

from src.stock_data import cn_to_yf

# 东方财富直连（绕过 VPN 代理，走中国 IP）
_DIRECT  = {"http": None, "https": None}
_HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}


def _fetch_eastmoney_news(keyword: str, limit: int = 8) -> list[dict]:
    """东方财富新闻搜索，显式绕过代理走中国直连。"""
    results: list[dict] = []
    try:
        url = "https://np-listapi.eastmoney.com/comm/wap/getListInfo"
        params = {
            "client": "wap", "type": "1",
            "mTypeAndCode": "0",
            "keyword": keyword,
            "pageSize": limit, "pageIndex": 1,
        }
        resp = requests.get(url, params=params, proxies=_DIRECT, headers=_HEADERS, timeout=6)
        for item in (resp.json().get("data") or {}).get("list", [])[:limit]:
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
    return results


def _fetch_google_news_cn(keyword: str, limit: int = 8) -> list[dict]:
    """
    Google News RSS 中文搜索。
    不设置 proxies（自动走系统代理 / VPN PAC），
    在云端（无代理）也能直接访问 Google。
    来源覆盖：证券时报、财新、第一财经、财联社、新浪财经、AASTOCKS 等。
    """
    results: list[dict] = []
    try:
        q = quote(f"{keyword} 股票")
        url = f"https://news.google.com/rss/search?q={q}&hl=zh-CN&gl=CN&ceid=CN:zh-Hans"
        resp = requests.get(url, headers=_HEADERS, timeout=10)
        resp.raise_for_status()
        root = ET.fromstring(resp.content)
        for item in root.findall(".//item")[:limit]:
            title   = item.findtext("title", "")
            link    = item.findtext("link", "")
            pub     = item.findtext("pubDate", "")
            src_el  = item.find("source")
            source  = src_el.text if src_el is not None else "Google News"
            try:
                date_str = parsedate_to_datetime(pub).strftime("%Y-%m-%d") if pub else ""
            except Exception:
                date_str = pub[:10] if pub else ""
            # RSS title 格式："文章标题 - 来源"，拆开
            if " - " in title:
                title, source = title.rsplit(" - ", 1)
            if title.strip():
                results.append({
                    "title": title.strip(),
                    "url": link,
                    "source": source.strip(),
                    "date": date_str,
                    "lang": "zh",
                })
    except Exception:
        pass
    return results


def fetch_us_news(ticker: str, limit: int = 8) -> list[dict]:
    results: list[dict] = []
    try:
        tf = yf.Ticker(ticker)
        for item in (tf.news or [])[:limit]:
            content = item.get("content", {})
            title   = content.get("title", item.get("title", ""))
            url     = content.get("canonicalUrl", {}).get("url", "") or item.get("link", "")
            pub     = content.get("pubDate", item.get("providerPublishTime", ""))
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


def fetch_cn_news(keyword: str, cn_stocks: list[str] | None = None, limit: int = 8) -> list[dict]:
    """
    A股中文新闻抓取优先级：
    1. 东方财富（直连中国 IP，API 有效时速度最快）
    2. Google News RSS（经 VPN/系统代理访问，覆盖证券时报/财新/财联社等）
    3. Yahoo Finance 个股英文新闻（兜底）
    """
    results: list[dict] = []

    # 1. 东方财富（直连）
    results += _fetch_eastmoney_news(keyword, limit)

    # 2. Google News RSS（主力中文源）
    if len(results) < 3:
        results += _fetch_google_news_cn(keyword, limit - len(results))

    # 3. Yahoo Finance 英文兜底（限速保护）
    if len(results) < 3 and cn_stocks:
        for code in cn_stocks[:3]:
            time.sleep(0.4)
            for item in fetch_us_news(cn_to_yf(code), 2):
                results.append(item)
            if len(results) >= limit:
                break

    return results[:limit]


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
