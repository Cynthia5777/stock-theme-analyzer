# 主观主题分析仪 | Thematic Stock Analyzer

> A AI-powered dashboard for thematic equity research — identify related stocks, analyze investment logic, and aggregate news across A-share, HK, and US markets.

![Python](https://img.shields.io/badge/Python-3.11+-blue)
![Streamlit](https://img.shields.io/badge/Streamlit-1.35+-red)
![DeepSeek](https://img.shields.io/badge/LLM-DeepSeek-purple)
![License](https://img.shields.io/badge/License-MIT-green)

**Live Demo: [stock-theme-analyzer.streamlit.app](https://stock-theme-analyzer-uyyvxyq9bwnncbnxzkalzd.streamlit.app/)**

## 功能 Features

- **主题 → 标的**：输入投资主题，AI 自动识别 A股 / 港股 / 美股相关标的
- **走势图表**：60日价格走势，标注涨跌幅
- **深度分析**：投资逻辑、标的影响、风险因素、短期展望
- **新闻聚合**：中英文新闻实时汇总，含来源链接和 AI 摘要
- **多市场支持**：可选择 A股、港股、美股或全市场

## 截图 Screenshot

> *(添加截图)*

## 快速开始 Quickstart

```bash
# 1. 克隆项目
git clone https://github.com/<your-username>/stock-theme-analyzer.git
cd stock-theme-analyzer

# 2. 安装依赖
pip install -r requirements.txt

# 3. 配置 API Key
cp .env.example .env
# 编辑 .env，填入你的 DeepSeek API Key

# 4. 启动
streamlit run streamlit_app.py
```

## 技术栈 Stack

| 模块 | 技术 |
|------|------|
| LLM 推理 | DeepSeek API (OpenAI-compatible) |
| A股/港股数据 | akshare |
| 美股数据 | yfinance |
| 中文新闻 | akshare (东方财富) |
| 英文新闻 | yfinance (Yahoo Finance) |
| 前端 | Streamlit + Plotly |

## 项目结构

```
├── streamlit_app.py     # 主界面
├── src/
│   ├── config.py        # 配置
│   ├── llm_client.py    # DeepSeek 调用
│   ├── stock_data.py    # 股票数据
│   ├── news_fetcher.py  # 新闻抓取
│   └── analyzer.py      # 分析编排
├── requirements.txt
└── .env.example
```

## 费用估算

每次分析约消耗 5000-7000 input tokens + 1500 output tokens，使用 DeepSeek API 约 **$0.003/次**，100次/天约 $9/月。

## License

MIT
