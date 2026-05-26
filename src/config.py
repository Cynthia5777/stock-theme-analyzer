import os
from dotenv import load_dotenv

load_dotenv()

# 国内金融数据源不走代理（akshare 访问东方财富等域名）
_cn_domains = (
    "eastmoney.com,push2his.eastmoney.com,push2.eastmoney.com,"
    "finance.sina.com.cn,hq.sinajs.cn,stock.gtimg.cn,"
    "datacenter-web.eastmoney.com,nufm.dfcfw.com"
)
_existing = os.environ.get("no_proxy", "")
_merged = f"{_existing},{_cn_domains}" if _existing else _cn_domains
os.environ["no_proxy"] = _merged
os.environ["NO_PROXY"] = _merged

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
