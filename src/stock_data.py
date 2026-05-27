import pandas as pd
import requests
import yfinance as yf
from datetime import datetime, timedelta
from src.config import DEFAULT_PERIOD_DAYS

# 直连东方财富，不走任何代理
_DIRECT = {"http": None, "https": None}
_HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}


def _end_date() -> str:
    return datetime.today().strftime("%Y%m%d")


def _start_date() -> str:
    return (datetime.today() - timedelta(days=DEFAULT_PERIOD_DAYS)).strftime("%Y%m%d")


def _market_id(code: str) -> str:
    """东方财富 secid 前缀：沪市1，深市0。"""
    return "1" if code[:3] in ("600", "601", "603", "605", "688", "689", "500", "510", "511", "512", "513") else "0"


def fetch_cn_stock(code: str) -> dict:
    """直接调东方财富 K线 API，显式 proxies=None 绕过本地代理。"""
    try:
        url = "https://push2his.eastmoney.com/api/qt/stock/kline/get"
        params = {
            "fields1": "f1,f2,f3,f4,f5,f6",
            "fields2": "f51,f52,f53,f54,f55,f56",
            "ut": "7eea3edcaed734bea9cbfc24409ed989",
            "klt": "101",    # 日K
            "fqt": "1",      # 前复权
            "secid": f"{_market_id(code)}.{code}",
            "beg": _start_date(),
            "end": _end_date(),
        }
        resp = requests.get(url, params=params, proxies=_DIRECT, headers=_HEADERS, timeout=10)
        resp.raise_for_status()
        klines = resp.json()["data"]["klines"]

        records = []
        for k in klines:
            parts = k.split(",")
            records.append({"date": parts[0], "close": float(parts[2]), "volume": float(parts[5])})

        df = pd.DataFrame(records)
        df["date"] = pd.to_datetime(df["date"])
        current = df["close"].iloc[-1]
        start   = df["close"].iloc[0]
        pct = round((current - start) / start * 100, 2)
        return {
            "df": df,
            "current_price": round(current, 2),
            "pct_change": pct,
        }
    except Exception as e:
        return {"error": str(e)}


def fetch_hk_stock(code: str) -> dict:
    ticker = code if code.endswith(".HK") else f"{code}.HK"
    return _fetch_yf(ticker)


def fetch_us_stock(code: str) -> dict:
    return _fetch_yf(code)


def _fetch_yf(ticker: str) -> dict:
    try:
        tf = yf.Ticker(ticker)
        df = tf.history(period=f"{DEFAULT_PERIOD_DAYS}d")[["Close", "Volume"]]
        df = df.reset_index().rename(columns={"Date": "date", "Close": "close", "Volume": "volume"})
        df["date"] = pd.to_datetime(df["date"]).dt.tz_localize(None)
        current = float(df["close"].iloc[-1])
        start   = float(df["close"].iloc[0])
        pct = round((current - start) / start * 100, 2)
        return {
            "df": df[["date", "close", "volume"]],
            "current_price": round(current, 2),
            "pct_change": pct,
        }
    except Exception as e:
        return {"error": str(e)}


def fetch_stock(code: str, market: str) -> dict:
    if market == "CN":
        return fetch_cn_stock(code)
    elif market == "HK":
        return fetch_hk_stock(code)
    elif market == "US":
        return fetch_us_stock(code)
    return {}
