import os

# 必须在所有其他 import 之前清掉代理，否则 akshare 的 requests session
# 会在建立时读取代理设置，之后再改环境变量已经来不及
for _k in ["http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY", "all_proxy", "ALL_PROXY"]:
    os.environ.pop(_k, None)
os.environ["no_proxy"] = "*"
os.environ["NO_PROXY"] = "*"

import streamlit as st
import plotly.graph_objects as go
import pandas as pd

# 云端部署时从 st.secrets 注入环境变量，本地从 .env 读取
try:
    for _k, _v in st.secrets.items():
        if _k not in os.environ:
            os.environ[_k] = str(_v)
except Exception:
    pass

from src.config import MARKET_OPTIONS, DEEPSEEK_API_KEY
from src.analyzer import run_analysis

# ── 页面配置 ─────────────────────────────────────────────
st.set_page_config(
    page_title="主观主题分析仪",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── 样式 ─────────────────────────────────────────────────
st.markdown("""
<style>
    .main-title { font-size: 2rem; font-weight: 700; margin-bottom: 0; }
    .sub-title  { color: #6b7280; font-size: 0.95rem; margin-bottom: 1.5rem; }
    .tag-green  { background:#dcfce7; color:#16a34a; padding:2px 8px; border-radius:4px; font-size:0.8rem; }
    .tag-red    { background:#fee2e2; color:#dc2626; padding:2px 8px; border-radius:4px; font-size:0.8rem; }
    .tag-gray   { background:#f3f4f6; color:#6b7280; padding:2px 8px; border-radius:4px; font-size:0.8rem; }
    .card       { background:#f9fafb; border:1px solid #e5e7eb; border-radius:8px; padding:1rem; margin-bottom:0.75rem; }
    .news-title { font-weight:600; font-size:0.95rem; }
    .news-meta  { color:#9ca3af; font-size:0.8rem; margin-top:2px; }
    .section-label { font-size:0.75rem; font-weight:600; color:#6b7280; text-transform:uppercase;
                     letter-spacing:0.05em; margin-bottom:0.5rem; }
    .metric-box { background:#fff; border:1px solid #e5e7eb; border-radius:8px;
                  padding:0.75rem 1rem; text-align:center; }
    .metric-val { font-size:1.4rem; font-weight:700; }
    .metric-lbl { font-size:0.75rem; color:#6b7280; }
    div[data-testid="stHorizontalBlock"] { gap: 0.75rem; }
</style>
""", unsafe_allow_html=True)


# ── 标题 ─────────────────────────────────────────────────
st.markdown('<div class="main-title">📈 主观主题分析仪</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">输入投资主题，AI 自动识别相关标的、分析逻辑、汇总新闻</div>', unsafe_allow_html=True)

# ── API Key 检查 ──────────────────────────────────────────
if not DEEPSEEK_API_KEY:
    st.error("未检测到 DEEPSEEK_API_KEY，请在 .env 文件中配置后重启。")
    st.stop()

# ── 输入区 ────────────────────────────────────────────────
col_input, col_market, col_btn = st.columns([4, 1.5, 1])
with col_input:
    theme = st.text_input(
        "投资主题",
        placeholder="例如：AI算力、固态电池、创新药出海、美联储降息...",
        label_visibility="collapsed",
    )
with col_market:
    market_label = st.selectbox(
        "市场",
        list(MARKET_OPTIONS.keys()),
        label_visibility="collapsed",
    )
with col_btn:
    run_btn = st.button("开始分析", type="primary", use_container_width=True)

st.divider()

# ── 主逻辑 ────────────────────────────────────────────────
if run_btn:
    if not theme.strip():
        st.warning("请输入投资主题")
        st.stop()

    market_code = MARKET_OPTIONS[market_label]

    with st.spinner("正在分析，预计需要 15-30 秒..."):
        try:
            result = run_analysis(theme.strip(), market_code)
        except Exception as e:
            st.error(f"分析失败：{e}")
            st.stop()

    analysis = result["analysis"]
    stocks   = result["stocks"]
    news     = result["news"]

    # ── 顶部摘要 ──────────────────────────────────────────
    outlook_color = {
        "乐观": "tag-green", "中性": "tag-gray", "谨慎": "tag-red"
    }.get(analysis.get("outlook", "")[:2], "tag-gray")

    st.markdown(f"### {analysis.get('summary', theme)}")
    st.markdown(
        f'<span class="{outlook_color}">展望：{analysis.get("outlook", "")}</span>',
        unsafe_allow_html=True,
    )
    st.markdown("")

    # ── 三列：逻辑 / 影响 / 风险 ─────────────────────────
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown('<div class="section-label">投资逻辑</div>', unsafe_allow_html=True)
        st.info(analysis.get("logic", ""))
    with c2:
        st.markdown('<div class="section-label">标的影响</div>', unsafe_allow_html=True)
        st.success(analysis.get("impact", ""))
    with c3:
        st.markdown('<div class="section-label">风险因素</div>', unsafe_allow_html=True)
        st.warning(analysis.get("risks", ""))

    st.divider()

    # ── 标的走势 + 新闻 两栏 ──────────────────────────────
    left, right = st.columns([3, 2], gap="large")

    with left:
        st.markdown("#### 相关标的走势")
        for s in stocks:
            df: pd.DataFrame | None = s.get("df")
            pct = s.get("pct_change")
            price = s.get("current_price")
            err = s.get("error")

            pct_str = f"{'+' if pct and pct > 0 else ''}{pct}%" if pct is not None else "N/A"
            pct_color = "#16a34a" if (pct or 0) > 0 else "#dc2626"

            header_cols = st.columns([3, 1, 1])
            header_cols[0].markdown(f"**{s['name']}** `{s['code']}`  <span style='color:#9ca3af;font-size:0.8rem'>{s.get('reason','')}</span>", unsafe_allow_html=True)
            if price:
                header_cols[1].markdown(f"<div style='text-align:right;font-weight:600'>{price}</div>", unsafe_allow_html=True)
            if pct is not None:
                header_cols[2].markdown(f"<div style='text-align:right;color:{pct_color};font-weight:600'>{pct_str}</div>", unsafe_allow_html=True)

            if err:
                st.caption(f"数据获取失败：{err}")
            elif df is not None and not df.empty:
                fig = go.Figure()
                fig.add_trace(go.Scatter(
                    x=df["date"], y=df["close"],
                    mode="lines",
                    line=dict(color=pct_color, width=1.8),
                    fill="tozeroy",
                    fillcolor=f"rgba({'22,163,74' if (pct or 0) > 0 else '220,38,38'},0.08)",
                    hovertemplate="%{x|%Y-%m-%d}<br>%{y:.2f}<extra></extra>",
                ))
                fig.update_layout(
                    height=160,
                    margin=dict(l=0, r=0, t=0, b=0),
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    xaxis=dict(showgrid=False, showticklabels=True, tickfont=dict(size=10)),
                    yaxis=dict(showgrid=True, gridcolor="#f3f4f6", tickfont=dict(size=10)),
                    showlegend=False,
                )
                st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
            else:
                st.caption("暂无走势数据")

            st.markdown("---")

    with right:
        st.markdown("#### 相关新闻")
        if not news:
            st.caption("暂未获取到相关新闻")
        for n in news:
            lang_tag = "🇨🇳" if n.get("lang") == "zh" else "🇺🇸"
            title = n.get("title", "")
            url   = n.get("url", "")
            source = n.get("source", "")
            date   = n.get("date", "")
            key_point = n.get("key_point", "")

            title_html = f'<a href="{url}" target="_blank" style="text-decoration:none;color:#111">{title}</a>' if url else title

            st.markdown(f"""
<div class="card">
  <div class="news-title">{lang_tag} {title_html}</div>
  <div class="news-meta">{source} · {date}</div>
  {"<div style='font-size:0.85rem;color:#374151;margin-top:6px'>💡 " + key_point + "</div>" if key_point else ""}
</div>
""", unsafe_allow_html=True)

else:
    # 空状态提示
    st.markdown("""
<div style="text-align:center;padding:4rem 0;color:#9ca3af">
  <div style="font-size:3rem">📊</div>
  <div style="font-size:1.1rem;margin-top:1rem">输入主题，一键生成主观分析报告</div>
  <div style="font-size:0.85rem;margin-top:0.5rem">支持 A股 · 港股 · 美股</div>
</div>
""", unsafe_allow_html=True)
