import os
import contextlib
import pandas as pd
import yfinance as yf
from datetime import datetime, timedelta
from src.config import DEFAULT_PERIOD_DAYS

try:
    import akshare as ak
    AKSHARE_AVAILABLE = True
except Exception:
    AKSHARE_AVAILABLE = False

_PROXY_KEYS = ["http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY", "all_proxy", "ALL_PROXY"]

@contextlib.contextmanager
def _no_proxy():
    """调用国内数据源时临时摘掉代理，结束后还原。"""
    saved = {k: os.environ.pop(k, None) for k in _PROXY_KEYS}
    try:
        yield
    finally:
        for k, v in saved.items():
            if v is not None:
                os.environ[k] = v


def _end_date() -> str:
    return datetime.today().strftime("%Y%m%d")


def _start_date() -> str:
    return (datetime.today() - timedelta(days=DEFAULT_PERIOD_DAYS)).strftime("%Y%m%d")


def fetch_cn_stock(code: str) -> dict:
    """拉取A股历史行情。code为6位数字。"""
    if not AKSHARE_AVAILABLE:
        return {}
    try:
        with _no_proxy():
            df = ak.stock_zh_a_hist(
                symbol=code,
                period="daily",
                start_date=_start_date(),
                end_date=_end_date(),
                adjust="qfq",
            )
        df = df.rename(columns={"日期": "date", "收盘": "close", "成交量": "volume"})
        df["date"] = pd.to_datetime(df["date"])
        current = float(df["close"].iloc[-1])
        start = float(df["close"].iloc[0])
        pct = round((current - start) / start * 100, 2)
        return {
            "df": df[["date", "close", "volume"]],
            "current_price": current,
            "pct_change": pct,
        }
    except Exception as e:
        return {"error": str(e)}


def fetch_hk_stock(code: str) -> dict:
    """拉取港股历史行情。code格式：00700.HK"""
    ticker = code if code.endswith(".HK") else f"{code}.HK"
    return _fetch_yf(ticker)


def fetch_us_stock(code: str) -> dict:
    """拉取美股历史行情。"""
    return _fetch_yf(code)


def _fetch_yf(ticker: str) -> dict:
    try:
        tf = yf.Ticker(ticker)
        df = tf.history(period=f"{DEFAULT_PERIOD_DAYS}d")[["Close", "Volume"]]
        df = df.reset_index().rename(columns={"Date": "date", "Close": "close", "Volume": "volume"})
        df["date"] = pd.to_datetime(df["date"]).dt.tz_localize(None)
        current = float(df["close"].iloc[-1])
        start = float(df["close"].iloc[0])
        pct = round((current - start) / start * 100, 2)
        return {
            "df": df[["date", "close", "volume"]],
            "current_price": round(current, 2),
            "pct_change": pct,
        }
    except Exception as e:
        return {"error": str(e)}


def fetch_stock(code: str, market: str) -> dict:
    """统一入口，根据market路由到对应函数。"""
    if market == "CN":
        return fetch_cn_stock(code)
    elif market == "HK":
        return fetch_hk_stock(code)
    elif market == "US":
        return fetch_us_stock(code)
    return {}
