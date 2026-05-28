import os
from dotenv import load_dotenv

load_dotenv()

os.environ["no_proxy"] = "*"
os.environ["NO_PROXY"] = "*"

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = "https://api.deepseek.com"
DEEPSEEK_MODEL = "deepseek-chat"

MARKET_OPTIONS = {
    "A股": "CN",
    "港股": "HK",
    "美股": "US",
    "全市场": "ALL",
}

# 每次分析拉取的新闻条数
NEWS_LIMIT = 8

# 股票走势默认周期（交易日）
DEFAULT_PERIOD_DAYS = 60
