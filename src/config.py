import os
from dotenv import load_dotenv

load_dotenv()

# 所有请求绕过本地代理直连（akshare session 在 import 时创建，必须在启动前设置）
# 云端部署无代理不影响；本地开发时 DeepSeek/东方财富/Yahoo Finance 均可直连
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
